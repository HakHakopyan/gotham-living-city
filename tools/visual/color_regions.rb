#!/usr/bin/env ruby
require 'json'
require 'optparse'
require 'tempfile'

module ColorRegions
  class Error < StandardError; end
end
require_relative 'color_regions/inputs'
require_relative 'color_regions/analysis'

module ColorRegions
  module_function

  def run(path)
    manifest = JSON.parse(File.read(path))
    raise Error, 'manifest must be an object' unless manifest.is_a?(Hash)
    raise Error, 'unsupported schema' unless manifest['schema'] == 1
    frames = manifest.fetch('frames')
    relationships = manifest.fetch('relationships')
    nearest = manifest.fetch('nearest')
    raise Error, 'frames must be a nonempty object' unless frames.is_a?(Hash) && !frames.empty?
    unless nearest.is_a?(Hash) && nearest['subject'].is_a?(String)
      raise Error, 'nearest must be an object with a subject'
    end
    valid_pairs = relationships.is_a?(Array) && !relationships.empty? && relationships.all? do |pair|
      pair.is_a?(Array) && pair.size == 2 && pair.all? { |x| x.is_a?(String) } && pair[0] != pair[1]
    end
    raise Error, 'relationships must contain region pairs' unless valid_pairs
    results = {}
    frames.each do |name, spec|
      begin
        image, masks = load_frame(spec, File.dirname(File.expand_path(path)))
        results[name] = analyze_frame(image, masks, relationships, nearest)
      rescue Error, KeyError => e
        raise Error, "frame #{name} (input/analysis): #{e.message}"
      end
    end
    reference = nearest['reference_frame']
    if reference
      raise Error, "unknown reference frame #{reference}" unless results.key?(reference)
      reference_result = results[reference]['nearest']
      results.each_value do |frame|
        result = frame['nearest']
        result['reference_comparison'] = if result['status'] == 'tie' || reference_result['status'] == 'tie'
                                           'indeterminate'
                                         elsif result['closest'] == reference_result['closest']
                                           'matches_reference'
                                         else
                                           'differs_from_reference'
                                         end
      end
    end
    {
      'schema' => 1,
      'method' => 'median per-pixel CIE Lab D65; Euclidean delta E76; independent frames',
      'frames' => results
    }
  rescue KeyError, JSON::ParserError => e
    raise Error, "invalid manifest: #{e.message}"
  end
end

if $PROGRAM_NAME == __FILE__
  options = {}
  begin
    OptionParser.new do |parser|
      parser.on('--manifest PATH') { |value| options[:manifest] = value }
      parser.on('--out PATH') { |value| options[:out] = value }
    end.parse!
    unless options[:manifest] && options[:out] && ARGV.empty?
      raise ColorRegions::Error, 'usage: color_regions.rb --manifest PATH --out PATH'
    end
    manifest = File.expand_path(options[:manifest])
    output = File.expand_path(options[:out])
    if File.exist?(output) && File.identical?(manifest, output)
      raise ColorRegions::Error, "output must differ from the input manifest: #{output}"
    end
    report = ColorRegions.run(manifest)
    Tempfile.create(['color-review-', '.json'], File.dirname(output)) do |file|
      file.write(JSON.pretty_generate(report) + "\n")
      staged = file.path
      file.close
      File.rename(staged, output)
    end
  rescue ColorRegions::Error, OptionParser::ParseError, SystemCallError => e
    warn "color_regions: #{e.message}"
    exit 1
  end
end
