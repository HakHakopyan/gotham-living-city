# frozen_string_literal: true

require 'optparse'
require_relative '../reference_cutout/operation'

module ReferenceMaterialSamples
  ROLES = %w[surface appearance lighting].freeze
  ID = /\A[a-z0-9][a-z0-9_-]*\z/.freeze
  GRID_SIDE = 4
  MIN_CELL_PIXELS = 9

  module_function

  def validate(job)
    unless job.is_a?(Hash) && job['schema'] == 1
      raise ColorRegions::Error, 'expected a material sample job with schema 1'
    end
    sources = job.fetch('sources')
    slots = job.fetch('slots')
    samples = job.fetch('samples')
    unless sources.is_a?(Hash) && !sources.empty? && slots.is_a?(Array) && !slots.empty? &&
           slots.uniq.size == slots.size && slots.all? { |slot| slot.is_a?(String) && !slot.empty? } &&
           samples.is_a?(Array) && !samples.empty?
      raise ColorRegions::Error, 'sources, unique material slots and samples are required'
    end
    ids = samples.map do |sample|
      raise ColorRegions::Error, 'each sample must be an object' unless sample.is_a?(Hash)

      id = sample.fetch('id')
      unless id.is_a?(String) && ID.match?(id) && slots.include?(sample.fetch('slot')) &&
             sources.key?(sample.fetch('source')) && ROLES.include?(sample.fetch('role'))
        raise ColorRegions::Error, "invalid sample #{id.inspect}: check id, slot, source and role"
      end
      id
    end
    raise ColorRegions::Error, 'duplicate sample id' unless ids.uniq.size == ids.size
  end

  def palette(pixels)
    return nil if pixels.empty?

    ordered = pixels.sort_by { |red, green, blue| 2126 * red + 7152 * green + 722 * blue }
    [0.1, 0.5, 0.9].map { |q| '#%02X%02X%02X' % ordered[(q * (ordered.length - 1)).round] }
  end

  def measurements(image, bbox)
    width, height = image.values_at('width', 'height')
    groups = Array.new(GRID_SIDE ** 2) { [] }
    image.fetch('pixels').unpack('C*').each_slice(4).with_index do |(red, green, blue, alpha), index|
      next unless alpha == 255

      y, x = index.divmod(width)
      row = ((y + 1) * GRID_SIDE - 1) / height
      col = ((x + 1) * GRID_SIDE - 1) / width
      groups[row * GRID_SIDE + col] << [red, green, blue]
    end
    cells = groups.each_with_index.map do |pixels, index|
      row, col = index.divmod(GRID_SIDE)
      x, y = bbox.take(2)
      {
        'bbox' => [x + width * col / GRID_SIDE, y + height * row / GRID_SIDE,
                   x + width * (col + 1) / GRID_SIDE, y + height * (row + 1) / GRID_SIDE],
        'pixels' => pixels.size,
        'observed_srgb' => pixels.size >= MIN_CELL_PIXELS ? palette(pixels) : nil
      }
    end
    pixels = groups.flatten(1)
    { 'pixels' => pixels.size, 'observed_srgb' => palette(pixels), 'cells' => cells }
  end

  def run(path, out)
    started = Process.clock_gettime(Process::CLOCK_MONOTONIC)
    job = JSON.parse(File.read(path))
    validate(job)
    dir = File.dirname(File.expand_path(path))
    out = File.expand_path(out)
    Dir.mkdir(out)
    begin
      images = {}
      cutouts = {}
      entries = job.fetch('samples').to_h do |sample|
        id, slot, role, source = sample.values_at('id', 'slot', 'role', 'source')
        image = images[source] ||= ReferenceCutout.read_source(job.fetch('sources').fetch(source), dir)
        mask_entry = sample.fetch('mask')
        evidence = cutouts[[source, mask_entry]] ||= begin
          mask = ColorRegions.read_image(mask_entry, dir, true)
          observed = nil
          receipt = ReferenceCutout.write_cutout(image, mask, File.join(out, id)) do |cutout, bbox|
            observed = measurements(cutout, bbox)
          end
          texture = { 'path' => "#{id}/cutout.png", 'sha256' => receipt.fetch('cutout_sha256') }
          receipt.merge('texture' => texture, 'frame_size' => image.values_at('width', 'height'),
                        'measurements' => observed)
        end
        [id, evidence.merge('slot' => slot, 'role' => role, 'source' => source)]
      rescue ColorRegions::Error, KeyError => e
        raise ColorRegions::Error, "sample #{id}: #{e.message}"
      end
      slots = job.fetch('slots').to_h do |slot|
        measured = entries.select { |_, entry| entry.fetch('slot') == slot }.keys
        [slot, { 'status' => measured.empty? ? 'BLOCKED_REFERENCE' : 'OBSERVED', 'samples' => measured }]
      end
      report = {
        'schema' => 1, 'job_sha256' => Digest::SHA256.file(path).hexdigest,
        'treatment' => 'observed_srgb_with_source_lighting',
        'rank_percentiles' => [10, 50, 90], 'grid_side' => GRID_SIDE,
        'min_cell_pixels' => MIN_CELL_PIXELS, 'slots' => slots, 'samples' => entries,
        'seconds' => (Process.clock_gettime(Process::CLOCK_MONOTONIC) - started).round(3)
      }
      File.write(File.join(out, 'samples.json'), JSON.pretty_generate(report) + "\n")
    rescue StandardError
      FileUtils.remove_entry(out)
      raise
    end
  end
end

if $PROGRAM_NAME == __FILE__
  options = {}
  begin
    OptionParser.new do |parser|
      parser.on('--job PATH') { |value| options[:job] = value }
      parser.on('--out PATH') { |value| options[:out] = value }
    end.parse!
    unless options[:job] && options[:out] && ARGV.empty?
      raise ColorRegions::Error, 'usage: samples.rb --job PATH --out NEW_DIR'
    end
    ReferenceMaterialSamples.run(options[:job], options[:out])
  rescue ColorRegions::Error, OptionParser::ParseError, JSON::ParserError, KeyError, SystemCallError => e
    warn "reference materials: #{e.message}"
    exit 1
  end
end
