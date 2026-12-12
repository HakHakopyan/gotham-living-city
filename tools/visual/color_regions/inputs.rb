require 'digest'
require 'open3'

module ColorRegions
  module_function
  def command(*args)
    out, err, status = Open3.capture3('magick', *args)
    raise Error, "ImageMagick failed: #{err.strip}" unless status.success?
    out
  rescue Errno::ENOENT
    raise Error, 'ImageMagick executable magick not found'
  end

  def read_image(entry, dir, mask = false)
    raise Error, 'image entry requires path and sha256' unless entry.is_a?(Hash) && entry['path'].is_a?(String) && entry['sha256'].is_a?(String)
    path = File.expand_path(entry['path'], dir)
    raise Error, "missing file: #{path}" unless File.file?(path)
    actual = Digest::SHA256.file(path).hexdigest
    raise Error, "SHA-256 mismatch: #{path}" unless actual == entry['sha256'].downcase
    fmt, width, height = command('identify', '-format', '%m %w %h', path).split
    raise Error, "expected PNG: #{path}" unless fmt == 'PNG' && width && height
    width, height = width.to_i, height.to_i
    if mask
      raw = command(path, '-alpha', 'on', '-depth', '16', 'rgba:-').b
      raise Error, "invalid pixel data: #{path}" unless raw.bytesize == width * height * 8
      bytes = String.new(encoding: Encoding::BINARY)
      (width * height).times do |i|
        pixel = raw.byteslice(i*8, 8)
        unless pixel == "\x00\x00\x00\x00\x00\x00\xff\xff".b || pixel == "\xff\xff\xff\xff\xff\xff\xff\xff".b
          raise Error, "mask must be opaque binary black/white: #{path}"
        end
        bytes << (pixel.getbyte(0) == 255 ? "\xff\xff\xff\xff".b : "\x00\x00\x00\xff".b)
      end
    else
      bytes = command(path, '-alpha', 'on', '-depth', '8', 'rgba:-').b
      raise Error, "invalid pixel data: #{path}" unless bytes.bytesize == width * height * 4
    end
    { 'width' => width, 'height' => height, 'pixels' => bytes, 'sha256' => actual }
  end

  def load_frame(spec, dir)
    raise Error, 'input frame must be an object' unless spec.is_a?(Hash)
    image = read_image(spec.fetch('image'), dir)
    masks = spec.fetch('masks')
    raise Error, 'input masks must be an object' unless masks.is_a?(Hash) && !masks.empty?
    entries = {}
    masks.each do |name, item|
      begin
        mask = read_image(item, dir, true)
        mask['path'] = File.expand_path(item['path'], dir)
        unless mask.values_at('width', 'height') == image.values_at('width', 'height')
          raise Error, "dimensions differ: #{mask['path']}"
        end
        entries[name] = mask
      rescue Error => e
        raise Error, "input mask #{name}: #{e.message}"
      end
    end
    [image, entries]
  end

end
