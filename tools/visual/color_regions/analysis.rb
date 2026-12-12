module ColorRegions
  module_function
  def lab(r, g, b)
    rgb = [r, g, b].map do |n|
      c = n / 255.0
      c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055)**2.4
    end
    r, g, b = rgb
    xyz = [(0.4124564*r + 0.3575761*g + 0.1804375*b)/0.95047,
           0.2126729*r + 0.7151522*g + 0.0721750*b,
           (0.0193339*r + 0.1191920*g + 0.9503041*b)/1.08883]
    f = xyz.map { |v| v > 0.008856451679 ? v**(1.0/3) : (7.787037037*v + 16.0/116) }
    [116*f[1]-16, 500*(f[0]-f[1]), 200*(f[1]-f[2])]
  end

  def weighted_median(values, count)
    sorted = values.sort_by(&:first)
    lo = (count - 1) / 2
    hi = count / 2
    seen = 0
    a = b = nil
    sorted.each do |value, weight|
      seen += weight
      a = value if a.nil? && seen > lo
      if seen > hi
        b = value
        break
      end
    end
    (a + b) / 2.0
  end

  def distance(a, b)
    Math.sqrt(a.zip(b).map { |x, y| (x - y)**2 }.inject(0.0, :+))
  end

  def analyze_frame(image, entries, relationships, nearest)
    histograms = {}
    entries.each_key { |name| histograms[name] = Hash.new(0) }
    (image['width'] * image['height']).times do |i|
      selected = nil
      entries.each do |name, mask|
        next unless mask['pixels'].getbyte(4 * i) == 255
        if selected
          raise Error, "overlapping masks #{selected} and #{name} at pixel #{i}"
        end
        selected = name
      end
      next unless selected
      p = image['pixels']
      raise Error, "transparent image pixel at #{i}" if p.getbyte(4*i+3) != 255
      key = (p.getbyte(4*i) << 16) | (p.getbyte(4*i+1) << 8) | p.getbyte(4*i+2)
      histograms[selected][key] += 1
    end
    stats = histograms.each_with_object({}) do |(name, hist), output|
      count = hist.values.inject(0, :+)
      raise Error, "empty mask: #{name} (#{entries[name]['path']})" if count == 0
      points = hist.map { |key, n| [lab(key >> 16, (key >> 8) & 255, key & 255), n] }
      output[name] = { 'pixels' => count, 'median_lab' => 3.times.map { |i| weighted_median(points.map { |v, n| [v[i], n] }, count) }, 'mask_sha256' => entries[name]['sha256'] }
    end
    pairs = relationships.map do |a,b|
      raise Error, "unknown region #{a} or #{b}" unless stats[a] && stats[b]
      delta = stats[a]['median_lab'].zip(stats[b]['median_lab']).map { |x,y| x-y }
      { 'regions' => [a,b], 'delta_lab' => delta, 'delta_e76' => distance(stats[a]['median_lab'], stats[b]['median_lab']) }
    end
    subject = nearest.fetch('subject')
    candidates = nearest.fetch('candidates')
    raise Error, 'nearest needs at least two unique candidates' unless candidates.is_a?(Array) && candidates.uniq.size == candidates.size && candidates.size >= 2 && !candidates.include?(subject)
    raise Error, "unknown nearest subject #{subject}" unless stats[subject]
    distances = candidates.map do |name|
      raise Error, "unknown nearest candidate #{name}" unless stats[name]
      [name, distance(stats[subject]['median_lab'], stats[name]['median_lab'])]
    end.sort_by { |x| x[1] }
    winners = distances.select { |x| (x[1]-distances[0][1]).abs < 1e-9 }.map(&:first)
    { 'image_sha256' => image['sha256'], 'dimensions' => image.values_at('width','height'), 'regions' => stats, 'relationships' => pairs, 'nearest' => { 'subject' => subject, 'status' => winners.length > 1 ? 'tie' : 'closest', 'closest' => winners, 'distances' => distances.to_h } }
  end

end
