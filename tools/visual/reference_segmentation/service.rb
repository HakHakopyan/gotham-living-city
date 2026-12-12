# A private, single local SAM service. Ruby queues jobs for one Core ML process.
require 'fileutils'
require 'json'
require 'open3'
require 'rbconfig'
require 'socket'
require 'tempfile'
require 'timeout'

module SAM21
  RUNTIME = File.join(Dir.home, 'Library', 'Caches', 'WorldFactory-SAM21').freeze
  IDLE_SECONDS = 120
  JOB_TIMEOUT = 120
  MAX_MESSAGE_BYTES = 16_384

  class Error < StandardError; end

  class Session
    def initialize(config, log)
      @config = config
      @log = log
    end

    def request(job)
      unless @worker&.alive?
        close
        @input, @output, @worker = Open3.popen2(
          @config.fetch('worker'), '--serve', '--models', @config.fetch('models'), err: @log
        )
      end
      Timeout.timeout(JOB_TIMEOUT) do
        @input.puts(JSON.generate(job))
        @input.flush
        SAM21.read_message(@output)
      end
    rescue Timeout::Error, IOError, SystemCallError, JSON::ParserError, Error => error
      close
      raise Error, "SAM worker request failed: #{error.message}"
    end

    def pid
      @worker.pid if @worker&.alive?
    end

    def close
      @input.close if @input && !@input.closed?
      if @worker && !@worker.join(3)
        signal_worker('TERM')
        unless @worker.join(2)
          signal_worker('KILL')
          @worker.join
        end
      end
    ensure
      @output.close if @output && !@output.closed?
      @worker = @input = @output = nil
    end

    private

    def signal_worker(signal)
      Process.kill(signal, @worker.pid)
    rescue Errno::ESRCH
      # The worker may exit between the timed join and the signal.
    end
  end

  module_function

  def prepare_runtime
    FileUtils.mkdir_p(RUNTIME, mode: 0o700)
    info = File.lstat(RUNTIME)
    unless info.directory? && info.uid == Process.uid && (info.mode & 0o077).zero?
      raise Error, "SAM runtime directory must be private and owned by this user: #{RUNTIME}"
    end
  end

  def socket_path
    File.join(RUNTIME, 'broker.sock')
  end

  def configuration_path
    File.join(RUNTIME, 'backend.json')
  end

  def connect
    UNIXSocket.new(socket_path)
  rescue Errno::ENOENT, Errno::ECONNREFUSED
    nil
  end

  def read_message(io)
    line = io.gets("\n", MAX_MESSAGE_BYTES + 1)
    raise Error, 'missing or oversized service response' unless line && line.bytesize <= MAX_MESSAGE_BYTES && line.end_with?("\n")
    message = JSON.parse(line)
    raise Error, 'expected a JSON object' unless message.is_a?(Hash)
    message
  end

  def with_start_lock
    File.open(File.join(RUNTIME, 'start.lock'), File::RDWR | File::CREAT, 0o600) do |lock|
      lock.flock(File::LOCK_EX)
      yield
    end
  end

  def configure(worker, models)
    prepare_runtime
    desired = { 'worker' => File.realpath(worker), 'models' => File.realpath(models) }
    raise Error, "worker is not executable: #{worker}" unless File.file?(desired['worker']) && File.executable?(desired['worker'])
    raise Error, "model directory not found: #{models}" unless File.directory?(desired['models'])

    with_start_lock do
      current = JSON.parse(File.read(configuration_path)) if File.file?(configuration_path)
      return desired if current == desired

      connection = connect
      if connection
        connection.close
        raise Error, 'stop the existing SAM service before changing its configuration'
      end
      Tempfile.create(['sam21-config-', '.json'], RUNTIME) do |file|
        file.write(JSON.pretty_generate(desired) + "\n")
        staged = file.path
        file.close
        File.rename(staged, configuration_path)
      end
    end
    desired
  end

  def start_or_connect
    with_start_lock do
      connection = connect
      return connection if connection
      raise Error, 'run sam21.rb configure once before requesting a mask' unless File.file?(configuration_path)

      log = File.join(RUNTIME, 'service.log')
      pid = Process.spawn(RbConfig.ruby, __FILE__, in: File::NULL, out: [log, 'a', 0o600],
                         err: [:child, :out], pgroup: true)
      Process.detach(pid)
      deadline = Process.clock_gettime(Process::CLOCK_MONOTONIC) + 10
      loop do
        connection = connect
        return connection if connection
        break if Process.clock_gettime(Process::CLOCK_MONOTONIC) >= deadline
        sleep 0.05
      end
      raise Error, "SAM service did not start. See #{log}"
    end
  end

  def request(message, start: false)
    prepare_runtime
    connection = start ? start_or_connect : with_start_lock { connect }
    return { 'ok' => true, 'running' => false } unless connection

    connection.puts(JSON.generate(message))
    read_message(connection)
  ensure
    connection&.close
  end

  def serve
    prepare_runtime
    File.open(File.join(RUNTIME, 'broker.lock'), File::RDWR | File::CREAT, 0o600) do |lock|
      return unless lock.flock(File::LOCK_EX | File::LOCK_NB)

      config = JSON.parse(File.read(configuration_path))
      File.unlink(socket_path) if File.socket?(socket_path)
      server = UNIXServer.new(socket_path)
      server.listen(16)
      File.chmod(0o600, socket_path)
      session = Session.new(config, $stderr)
      begin
        loop do
          reason = serve_queue(server, session)
          closed = with_start_lock do
            # A request queued at the idle boundary gets served by this worker.
            next false if reason == :idle && IO.select([server], nil, nil, 0)
            shutdown(server, session)
            lock.flock(File::LOCK_UN)
            true
          end
          break if closed
        end
      ensure
        shutdown(server, session) unless server.closed?
      end
    end
  end

  def shutdown(server, session)
    server.close
    File.unlink(socket_path)
    session.close
  end

  def serve_queue(server, session)
    last_job = Process.clock_gettime(Process::CLOCK_MONOTONIC)
    loop do
      remaining = [0, IDLE_SECONDS - (Process.clock_gettime(Process::CLOCK_MONOTONIC) - last_job)].max
      return :idle unless IO.select([server], nil, nil, remaining)
      connection = server.accept
      stop = false
      begin
        job = Timeout.timeout(5) { read_message(connection) }
        case job['command']
        when 'status'
          reply = { 'ok' => true, 'running' => true, 'broker_pid' => Process.pid, 'worker_pid' => session.pid }
        when 'stop'
          stop = true
          reply = { 'ok' => true, 'stopping' => true }
        when 'mask'
          begin
            reply = session.request(job.slice('image', 'prompts', 'out')).merge('broker_pid' => Process.pid)
          ensure
            last_job = Process.clock_gettime(Process::CLOCK_MONOTONIC)
          end
        else
          raise Error, 'unknown SAM service command'
        end
      rescue Error, Timeout::Error, JSON::ParserError, IOError, SystemCallError => error
        reply = { 'ok' => false, 'error' => error.message }
      end
      begin
        connection.puts(JSON.generate(reply))
      rescue IOError, SystemCallError
        # A disconnected client must not stop or duplicate the shared worker.
      ensure
        connection.close
      end
      return :stop if stop
    end
  end
end

SAM21.serve if $PROGRAM_NAME == __FILE__
