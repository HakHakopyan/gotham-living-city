require 'minitest/autorun'
require 'tmpdir'
require 'fileutils'
require 'json'
require 'digest'
require 'open3'
require_relative '../color_regions'

class ReferenceCutoutTest < Minitest::Test
  def setup
    @dir = Dir.mktmpdir
    create_image('image.png', '5x5', '#4076ad', nil)
    create_image('mask.png', '5x5', 'black', 'point 1,1 point 2,1 point 2,2 point 3,3')
    @manifest = { 'schema' => 1, 'image' => entry('image.png'), 'mask' => entry('mask.png') }
  end

  def teardown
    FileUtils.remove_entry(@dir)
  end

  def create_image(name, size, background, draw)
    args = ['magick', '-size', size, "xc:#{background}"]
    args += ['-fill', 'white', '-draw', draw] if draw
    args << File.join(@dir, name)
    _out, err, status = Open3.capture3(*args)
    raise err unless status.success?
  end

  def entry(name)
    { 'path' => name, 'sha256' => Digest::SHA256.file(File.join(@dir, name)).hexdigest }
  end

  def run_cli
    manifest_path = File.join(@dir, 'manifest.json')
    File.write(manifest_path, JSON.generate(@manifest))
    script = File.expand_path('../reference_cutout.rb', __dir__)
    Open3.capture3('ruby', script, '--manifest', manifest_path, '--out', File.join(@dir, 'output'))
  end

  def test_asymmetric_cutout_preserves_pixels_and_transparency
    _out, err, status = run_cli
    assert status.success?, err
    output = File.join(@dir, 'output')
    receipt = JSON.parse(File.read(File.join(output, 'receipt.json')))
    assert_equal [1, 1, 4, 4], receipt['bbox']
    cutout_path = File.join(output, 'cutout.png')
    cutout = ColorRegions.read_image({ 'path' => cutout_path, 'sha256' => Digest::SHA256.file(cutout_path).hexdigest }, '/')
    assert_equal [3, 3], cutout.values_at('width', 'height')
    assert_equal [64, 118, 173, 255], cutout['pixels'].byteslice(0, 4).bytes
    assert_equal 0, cutout['pixels'].getbyte((2 * 3) * 4 + 3)
    mask_path = File.join(output, 'mask.png')
    assert_equal receipt['output_mask_sha256'], Digest::SHA256.file(mask_path).hexdigest
    assert_equal receipt['cutout_sha256'], Digest::SHA256.file(cutout_path).hexdigest
    _out, err, status = run_cli
    refute status.success?
    assert_match(/output already exists/, err)
  end

  def test_empty_mask
    create_image('mask.png', '5x5', 'black', nil)
    @manifest['mask'] = entry('mask.png')
    _out, err, status = run_cli
    refute status.success?
    assert_match(/empty/, err)
  end

  def test_wrong_dimensions
    create_image('mask.png', '4x5', 'white', nil)
    @manifest['mask'] = entry('mask.png')
    _out, err, status = run_cli
    refute status.success?
    assert_match(/dimensions differ/, err)
  end

  def test_wrong_sha
    @manifest['image']['sha256'] = '0' * 64
    _out, err, status = run_cli
    refute status.success?
    assert_match(/SHA-256 mismatch/, err)
  end
end
