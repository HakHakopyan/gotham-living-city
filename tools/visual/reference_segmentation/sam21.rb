#!/usr/bin/env ruby
require 'optparse'
require_relative 'service'

command = ARGV.shift
flags = case command
        when 'configure' then %w[worker models]
        when 'mask' then %w[image prompts out]
        when 'status', 'stop' then []
        else abort 'usage: sam21.rb configure | mask | status | stop'
        end
options = {}
begin
  OptionParser.new do |parser|
    flags.each { |flag| parser.on("--#{flag} PATH") { |path| options[flag] = File.expand_path(path) } }
  end.parse!
  unless ARGV.empty? && options.keys.sort == flags.sort
    raise SAM21::Error, "usage: sam21.rb #{command} #{flags.map { |flag| "--#{flag} PATH" }.join(' ')}"
  end
  result = if command == 'configure'
             SAM21.configure(options.fetch('worker'), options.fetch('models'))
           else
             SAM21.request(options.merge('command' => command), start: command == 'mask')
           end
  raise SAM21::Error, result.fetch('error', 'SAM request rejected') if result['ok'] == false
  puts JSON.generate(result)
rescue SAM21::Error, OptionParser::ParseError, Timeout::Error, JSON::ParserError, SystemCallError => error
  abort "sam21: #{error.message}"
end
