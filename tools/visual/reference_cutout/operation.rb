require 'fileutils'
require 'json'
require 'open3'
require_relative '../color_regions'

module ReferenceCutout
  module_function

  def bounds(mask)
    width = mask['width']
    height = mask['height']
    left = width
    top = height
    right = bottom = -1
    height.times do |y|
      width.times do |x|
        next unless mask['pixels'].getbyte((y * width + x) * 4) == 255
        left = [left, x].min
        top = [top, y].min
        right = [right, x].max
        bottom = [bottom, y].max
      end
    end
    raise ColorRegions::Error, 'input mask is empty' if right < 0
    [left, top, right + 1, bottom + 1]
  end

  def crop(image, mask, bbox)
    left, top, right, bottom = bbox
    output = String.new(encoding: Encoding::BINARY)
    cropped_mask = String.new(encoding: Encoding::BINARY)
    (top...bottom).each do |y|
      (left...right).each do |x|
        pos = (y * image['width'] + x) * 4
        included = mask['pixels'].getbyte(pos) == 255
        if included
          unless image['pixels'].getbyte(pos + 3) == 255
            raise ColorRegions::Error, "input image has transparent selected pixel at #{x},#{y}"
          end
          output << image['pixels'].byteslice(pos, 3) << "\xff".b
          cropped_mask << "\xff\xff\xff\xff".b
        else
          output << "\x00\x00\x00\x00".b
          cropped_mask << "\x00\x00\x00\xff".b
        end
      end
    end
    [output, cropped_mask]
  end

  def write_png(path, width, height, pixels)
    _out, err, status = Open3.capture3(
      'magick', '-size', "#{width}x#{height}", '-depth', '8', 'rgba:-',
      '-define', 'png:color-type=6', path, :stdin_data => pixels
    )
    raise ColorRegions::Error, "output PNG encoding failed: #{err.strip}" unless status.success?
  end

  def verify(path, expected, width, height, mask)
    entry = { 'path' => path, 'sha256' => Digest::SHA256.file(path).hexdigest }
    actual = ColorRegions.read_image(entry, '/', mask)
    unless actual.values_at('width', 'height') == [width, height] && actual['pixels'] == expected
      raise ColorRegions::Error, "output pixel verification failed: #{path}"
    end
  end

  def read_source(entry, dir)
    image = ColorRegions.read_image(entry, dir)
    path = File.expand_path(entry.fetch('path'), dir)
    if ColorRegions.command('identify', '-format', '%z', path).to_i > 8
      raise ColorRegions::Error, 'input image exceeds 8 bits per channel'
    end
    image
  end

  def write_cutout(image, mask, out)
    raise ColorRegions::Error, "output already exists: #{out}" if File.exist?(out)
    unless image.values_at('width', 'height') == mask.values_at('width', 'height')
      raise ColorRegions::Error, 'input mask dimensions differ from source'
    end
    bbox = bounds(mask)
    pixels, mask_pixels = crop(image, mask, bbox)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    Dir.mkdir(out)
    begin
      cutout_path = File.join(out, 'cutout.png')
      mask_path = File.join(out, 'mask.png')
      write_png(cutout_path, width, height, pixels)
      write_png(mask_path, width, height, mask_pixels)
      verify(cutout_path, pixels, width, height, false)
      verify(mask_path, mask_pixels, width, height, true)
      receipt = {
        'schema' => 1,
        'bbox' => bbox,
        'bbox_convention' => '[left, top, right, bottom)',
        'image_sha256' => image['sha256'],
        'mask_sha256' => mask['sha256'],
        'cutout_sha256' => Digest::SHA256.file(cutout_path).hexdigest,
        'output_mask_sha256' => Digest::SHA256.file(mask_path).hexdigest
      }
      File.write(File.join(out, 'receipt.json'), JSON.pretty_generate(receipt) + "\n")
      yield({ 'width' => width, 'height' => height, 'pixels' => pixels }, bbox) if block_given?
      receipt
    rescue StandardError
      FileUtils.remove_entry(out)
      raise
    end
  end

  def run(manifest_path, out)
    raise ColorRegions::Error, "output already exists: #{out}" if File.exist?(out)
    manifest = JSON.parse(File.read(manifest_path))
    unless manifest.is_a?(Hash) && manifest['schema'] == 1
      raise ColorRegions::Error, 'input manifest must be an object with schema 1'
    end
    dir = File.dirname(File.expand_path(manifest_path))
    image = read_source(manifest.fetch('image'), dir)
    mask = ColorRegions.read_image(manifest.fetch('mask'), dir, true)
    unless image.values_at('width', 'height') == mask.values_at('width', 'height')
      raise ColorRegions::Error, "input mask dimensions differ from source: #{manifest.fetch('mask').fetch('path')}"
    end
    write_cutout(image, mask, out)
  rescue KeyError, JSON::ParserError => e
    raise ColorRegions::Error, "invalid manifest: #{e.message}"
  end
end
