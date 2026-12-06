"""Verify the bounded live-weather example against its input and actual captures.
This is not a Mobile, device or artistic acceptance gate.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import struct
import zlib


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def near(actual, expected):
    require(isinstance(actual, (float, int)) and not isinstance(actual, bool)
            and math.isfinite(actual) and abs(actual - expected) < 1e-8,
            f"expected {expected}, got {actual}")


def png(path):
    raw = path.read_bytes()
    require(raw[:8] == b'\x89PNG\r\n\x1a\n', 'PNG signature')
    offset = 8
    chunks = []
    while offset < len(raw):
        require(offset + 12 <= len(raw), 'short PNG chunk')
        n, kind = struct.unpack_from('>I4s', raw, offset)
        end = offset + 12 + n
        require(end <= len(raw), 'truncated PNG chunk')
        data = raw[offset+8:end-4]
        require(zlib.crc32(kind + data) == struct.unpack_from('>I', raw, end-4)[0], 'PNG CRC')
        if not chunks:
            require(kind == b'IHDR' and n == 13 and struct.unpack_from('>II', data) == (768,432), 'PNG dimensions')
        chunks.append(kind)
        offset = end
        if kind == b'IEND':
            require(n == 0 and offset == len(raw), 'PNG trailing bytes')
            break
    require(chunks[-1:] == [b'IEND'] and b'IDAT' in chunks, 'PNG inventory')


def verify(layout, style, output):
    r = json.loads((output/'receipt.json').read_text())
    require(r['scope'] == 'live_weather_diagnostic_only', 'scope')
    require((r['renderer'], r['driver']) in [('gl_compatibility','opengl3'),('mobile','vulkan')], 'renderer/driver')
    require(r['layout_sha256'] == digest(layout) and r['style_sha256'] == digest(style), 'input identity')
    definition = json.loads(layout.read_text())
    conditions = {c['id']:c for c in definition['conditions']}
    require(r['view'] == next(v for v in definition['views'] if v['id']=='sidewalk_detail'), 'view identity')
    require(len(r['geometry_signature'])==64 and bool(r['camera']), 'scene signature')
    plans = {'rain':[('day',5,[5]),('wet_night',2500,[5,1250,2500]),('day',4000,[5,4000])],
             'snow':[('day',5,[5]),('snow_night',36000,[5,18000,36000]),('day',45000,[5,22500,45000])]}
    require(set(r['tracks']) == set(plans), 'track inventory')
    expected_files = set()
    total = 0
    for track, phases in plans.items():
        rows = iter(r['tracks'][track])
        water = snow = received = removed = 0.0
        elapsed = 0
        for phase,(condition,ticks,samples) in enumerate(phases):
            c=conditions[condition]
            rain_rate=c.get('rain_rate_mm_s',0.0)
            snow_rate=c.get('snow_rate_mm_s',0.0)
            temperature=c['temperature_c']
            for tick in range(1,ticks+1):
                elapsed+=1
                received+=(rain_rate+snow_rate)*0.1
                snow+=snow_rate*0.1
                melt=min(snow,max(temperature,0)*0.00001)
                snow-=melt
                water+=rain_rate*0.1+melt
                drained=water*(1-math.exp(-0.0002))
                water-=drained
                removed+=drained
                if tick not in samples:
                    continue
                row=next(rows)
                name=f'{track}_{phase}_{tick:05d}.png'
                require((row['phase'],row['tick'],row['elapsed_ticks'],row['png'])==(phase,tick,elapsed,name),'sample identity')
                w=row['weather']
                require(w['precipitation']==c.get('precipitation','clear') and w['surface_scope']=='representative_exposed_ground','forcing/scope')
                for field,value in [('temperature_c',temperature),('rain_rate_mm_s',rain_rate),('snow_rate_mm_s',snow_rate),('intensity',c.get('weather_intensity',0)),('cloud_cover',c['cloud_cover']),('fog_strength',c['fog_strength'])]:
                    near(w[field],value)
                require(len(w['wind_mps'])==3,'wind')
                for a,b in zip(w['wind_mps'],c['wind_mps']):
                    # Godot Vector3 stores float32 components.
                    near(a,struct.unpack('f',struct.pack('f',b))[0])
                for field,value in [('surface_water_mm',water),('snow_water_equivalent_mm',snow),('received_mm',received),('removed_mm',removed)]:
                    near(w['surface_memory'][field],value)
                near(received,water+snow+removed)
                near(w['wetness'],min(water,1)); near(w['snow_cover'],min(snow/10,1))
                near(row['road_wetness'],w['wetness'])
                require(len(row['tiles'])==6,'actual tile material inventory')
                for wet,cover in row['tiles']:
                    near(wet,w['wetness']); near(cover,w['snow_cover'])
                path=output/name
                require(digest(path)==row['sha256'],'frame digest')
                png(path)
                expected_files.add(name)
                total+=1
        require(next(rows,None) is None,'extra sample')
    require({p.name for p in output.glob('*.png')}==expected_files,'frame inventory')
    return total


if __name__=='__main__':
    print(f'PASS: {verify(*map(Path,sys.argv[1:]))} exact samples, forcing, physical stores, shader parameters and PNGs')
