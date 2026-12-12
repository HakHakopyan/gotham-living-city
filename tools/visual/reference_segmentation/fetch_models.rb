#!/usr/bin/env ruby
# Fetch the pinned Core ML model packages into an explicit local directory.
require 'digest'
require 'fileutils'
require 'json'
require 'open3'
require 'tmpdir'

abort 'usage: fetch_models.rb MODEL_DIRECTORY' unless ARGV.length == 1

destination = File.expand_path(ARGV.first)
lock = JSON.parse(File.read(File.join(__dir__, 'models.lock.json')))
files = lock.fetch('files')
base_url = "https://huggingface.co/#{lock.fetch('repository')}/resolve/#{lock.fetch('revision')}"

def verify(path, entry)
  unless File.file?(path) && File.size(path) == entry.fetch('bytes') &&
         Digest::SHA256.file(path).hexdigest == entry.fetch('sha256')
    raise "model file failed size or SHA-256 verification: #{path}"
  end
end

begin
  if File.exist?(destination)
    files.each { |entry| verify(File.join(destination, entry.fetch('path')), entry) }
  else
    parent = File.dirname(destination)
    FileUtils.mkdir_p(parent)
    staging = Dir.mktmpdir('.sam21-download-', parent)
    begin
      files.each do |entry|
        relative = entry.fetch('path')
        local_path = File.join(staging, relative)
        FileUtils.mkdir_p(File.dirname(local_path))
        _, error, status = Open3.capture3(
          'curl', '--fail', '--silent', '--show-error', '--location',
          '--retry', '2', '--max-time', '90', '--output', local_path,
          "#{base_url}/#{relative}"
        )
        raise "download failed for #{relative}: #{error.strip}" unless status.success?
        verify(local_path, entry)
      end
      File.rename(staging, destination)
    ensure
      FileUtils.remove_entry(staging) if File.directory?(staging)
    end
  end
  puts "Verified #{files.length} files at #{lock.fetch('revision')} in #{destination}"
rescue StandardError => error
  abort "fetch_models: #{error.message}"
end
