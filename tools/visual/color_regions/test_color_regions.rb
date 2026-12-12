require 'minitest/autorun'
require 'tmpdir'
require 'json'
require 'digest'
require 'open3'
require_relative '../color_regions'

class ColorRegionsTest < Minitest::Test
  def setup
    @dir = Dir.mktmpdir
    image('image.png', 'red', 'green', 'blue')
    image('a.png', 'white', 'black', 'black')
    image('b.png', 'black', 'white', 'black')
    image('c.png', 'black', 'black', 'white')
    @manifest = {'schema'=>1, 'relationships'=>[['a','b'],['a','c'],['b','c']], 'nearest'=>{'subject'=>'a','candidates'=>['b','c']}, 'frames'=>{'test'=>{'image'=>entry('image.png'),'masks'=>%w[a b c].each_with_object({}) { |n,h| h[n]=entry(n+'.png') }}}}
  end

  def teardown
    FileUtils.remove_entry(@dir)
  end

  def image(name, a,b,c)
    _out, err, status = Open3.capture3('magick', '-size', '3x1', 'xc:black', '-fill', a, '-draw', 'point 0,0', '-fill', b, '-draw', 'point 1,0', '-fill', c, '-draw', 'point 2,0', File.join(@dir,name))
    raise err unless status.success?
  end

  def entry(name)
    {'path'=>name,'sha256'=>Digest::SHA256.file(File.join(@dir,name)).hexdigest}
  end

  def run_manifest
    path = File.join(@dir, 'manifest.json')
    File.write(path, JSON.generate(@manifest))
    ColorRegions.run(path)
  end

  def test_lab_and_generic_ranking
    r = run_manifest['frames']['test']
    assert_in_delta 53.2408, r['regions']['a']['median_lab'][0], 0.001
    assert_equal 'closest',r['nearest']['status']
    assert_equal ['b'],r['nearest']['closest']
    assert_in_delta 176.314, r['relationships'][1]['delta_e76'], 0.02
  end

  def test_empty_mask
    image('a.png','black','black','black')
    @manifest['frames']['test']['masks']['a']=entry('a.png')
    assert_match(/frame test.*empty mask: a/,assert_raises(ColorRegions::Error) { run_manifest }.message)
  end

  def test_overlapping_masks
    image('a.png','white','white','black')
    @manifest['frames']['test']['masks']['a']=entry('a.png')
    assert_match(/overlapping masks/,assert_raises(ColorRegions::Error) { run_manifest }.message)
  end

  def test_incorrect_sha
    @manifest['frames']['test']['masks']['a']['sha256']='0'*64
    assert_match(/SHA-256 mismatch.*a.png/,assert_raises(ColorRegions::Error) { run_manifest }.message)
  end

  def test_tie
    image('image.png','red','green','green')
    @manifest['frames']['test']['image']=entry('image.png')
    assert_equal 'tie',run_manifest['frames']['test']['nearest']['status']
  end
  def test_reference_comparison
    @manifest['frames']['other'] = Marshal.load(Marshal.dump(@manifest['frames']['test']))
    @manifest['nearest']['reference_frame'] = 'test'
    results = run_manifest['frames']
    assert_equal 'matches_reference', results['other']['nearest']['reference_comparison']
    image('image2.png', 'red', 'green', 'green')
    @manifest['frames']['other']['image'] = entry('image2.png')
    assert_equal 'indeterminate', run_manifest['frames']['other']['nearest']['reference_comparison']
  end

  def test_cli_rejects_non_object_manifest
    path = File.join(@dir, 'invalid.json')
    File.write(path, '[]')
    executable = File.expand_path('../color_regions.rb', __dir__)
    _out, err, status = Open3.capture3('ruby', executable, '--manifest', path, '--out', File.join(@dir, 'out.json'))
    refute status.success?
    assert_match(/manifest must be an object/, err)
  end

  def test_cli_preserves_input_if_output_is_same_file
    path = File.join(@dir, 'manifest.json')
    content = JSON.generate(@manifest)
    File.write(path, content)
    executable = File.expand_path('../color_regions.rb', __dir__)
    _out, error, status = Open3.capture3('ruby', executable, '--manifest', path, '--out', path)
    refute status.success?
    assert_match(/output must differ from the input manifest/, error)
    assert_equal content, File.read(path)
  end

end
