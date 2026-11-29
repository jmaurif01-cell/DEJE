#!/usr/bin/env python3
import sys
import re
import statistics

def parse_log(filepath):
    fps_list = []
    preparing_list = []
    copies_ms_list = []
    copies_mb_list = []
    textures_ms_list = []
    textures_mb_list = []
    no_room_count = 0
    memory_pressure_count = 0
    dropped_pipelines_count = 0
    physical_free_min = float('inf')

    # Regex patterns
    fps_pattern = re.compile(r'([\d\.]+)\s+fps,\s+([\d\.]+)\s+ms/frame\s+\(([\d\.]+)\s+preparing:\s+copies\s+([\d\.]+)\s+ms\s+([\d\.]+)\s+MB,\s+textures\s+([\d\.]+)\s+ms\s+([\d\.]+)\s+MB')
    no_room_pattern = re.compile(r'no room')
    pressure_pattern = re.compile(r'host memory pressure', re.IGNORECASE)
    dropped_pattern = re.compile(r'dropped\s+\d+\s+without a host pipeline')
    free_mib_pattern = re.compile(r'physical_free_mib=(\d+)')

    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                if no_room_pattern.search(line):
                    no_room_count += 1
                if pressure_pattern.search(line):
                    memory_pressure_count += 1
                if dropped_pattern.search(line):
                    dropped_pipelines_count += 1

                m_free = free_mib_pattern.search(line)
                if m_free:
                    val = int(m_free.group(1))
                    if val < physical_free_min:
                        physical_free_min = val

                m_fps = fps_pattern.search(line)
                if m_fps:
                    fps = float(m_fps.group(1))
                    prep = float(m_fps.group(3))
                    c_ms = float(m_fps.group(4))
                    c_mb = float(m_fps.group(5))
                    t_ms = float(m_fps.group(6))
                    t_mb = float(m_fps.group(7))

                    fps_list.append(fps)
                    preparing_list.append(prep)
                    copies_ms_list.append(c_ms)
                    copies_mb_list.append(c_mb)
                    textures_ms_list.append(t_ms)
                    textures_mb_list.append(t_mb)
    except Exception as e:
        print(f"Error reading {filepath}: {e}", file=sys.stderr)
        return None

    if not fps_list:
        print(f"No performance metrics found in {filepath}", file=sys.stderr)
        return {
            'file': filepath,
            'fps_median': 0, 'fps_p5': 0, 'prep_mean': 0,
            'copies_ms': 0, 'copies_mb': 0, 'copies_ms_per_mb': 0,
            'textures_ms_per_mb': 0, 'no_room': no_room_count,
            'min_physical_free_mib': physical_free_min if physical_free_min != float('inf') else 'N/A',
            'pressure': memory_pressure_count, 'dropped': dropped_pipelines_count
        }

    fps_sorted = sorted(fps_list)
    median_fps = statistics.median(fps_sorted)
    p5_idx = int(len(fps_sorted) * 0.05)
    p5_fps = fps_sorted[p5_idx]

    prep_mean = statistics.mean(preparing_list) if preparing_list else 0
    total_copies_ms = sum(copies_ms_list)
    total_copies_mb = sum(copies_mb_list)
    copies_ms_per_mb = (total_copies_ms / total_copies_mb) if total_copies_mb > 0 else 0

    total_textures_ms = sum(textures_ms_list)
    total_textures_mb = sum(textures_mb_list)
    textures_ms_per_mb = (total_textures_ms / total_textures_mb) if total_textures_mb > 0 else 0

    return {
        'file': filepath,
        'fps_median': round(median_fps, 2),
        'fps_p5': round(p5_fps, 2),
        'prep_mean': round(prep_mean, 2),
        'copies_ms': round(statistics.mean(copies_ms_list), 2),
        'copies_mb': round(statistics.mean(copies_mb_list), 2),
        'copies_ms_per_mb': round(copies_ms_per_mb, 4),
        'textures_ms_per_mb': round(textures_ms_per_mb, 4),
        'no_room': no_room_count,
        'min_physical_free_mib': physical_free_min if physical_free_min != float('inf') else 'N/A',
        'pressure': memory_pressure_count,
        'dropped': dropped_pipelines_count
    }

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 -I tools/bench_compare.py <log1> [log2 ...]")
        sys.exit(1)

    results = []
    for path in sys.argv[1:]:
        res = parse_log(path)
        if res:
            results.append(res)

    if not results:
        print("No valid logs analyzed.")
        sys.exit(0)

    # Print comparison table
    print(f"{'Log File':<35} | {'Median FPS':<10} | {'P5 FPS':<8} | {'Prep(ms)':<8} | {'Cpy(ms)':<8} | {'Cpy(MB)':<8} | {'Cpy ms/MB':<10} | {'Tex ms/MB':<10} | {'No Room':<8} | {'Min FreeMB':<10} | {'Press':<6} | {'Drop':<6}")
    print("-" * 150)
    for r in results:
        print(f"{r['file']:<35} | {r['fps_median']:<10} | {r['fps_p5']:<8} | {r['prep_mean']:<8} | {r['copies_ms']:<8} | {r['copies_mb']:<8} | {r['copies_ms_per_mb']:<10} | {r['textures_ms_per_mb']:<10} | {r['no_room']:<8} | {str(r['min_physical_free_mib']):<10} | {r['pressure']:<6} | {r['dropped']:<6}")

if __name__ == '__main__':
    main()
