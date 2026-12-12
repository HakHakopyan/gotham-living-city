#!/usr/bin/env ruby
require 'optparse'
require_relative 'reference_cutout/operation'

options = {}
begin
  OptionParser.new do |parser|
    parser.on('--manifest PATH') { |value| options[:manifest] = value }
    parser.on('--out PATH') { |value| options[:out] = value }
  end.parse!
  unless options[:manifest] && options[:out] && ARGV.empty?
    raise ColorRegions::Error, 'usage: reference_cutout.rb --manifest PATH --out NEW_DIR'
  end
  ReferenceCutout.run(options[:manifest], options[:out])
rescue ColorRegions::Error, OptionParser::ParseError, SystemCallError => e
  warn "reference_cutout: #{e.message}"
  exit 1
end
