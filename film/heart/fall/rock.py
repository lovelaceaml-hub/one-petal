"""Map the two restored stone scans to one fine, non-repeating capstone."""
from pathlib import Path
import argparse
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def texture(out):
    data = ROOT / 'world/wg/cache'
    planes = []
    for name in ['rock_boulder_dry', 'gravelly_sand']:
        stem = 'tex_' + name
        rgb = np.load(data / (stem+'_diff_4k.npy'), mmap_mode='r')
        height = np.load(data / (stem+'_disp_4k.npy'), mmap_mode='r')
        print(name, rgb.shape, rgb.dtype, height.shape, height.dtype, flush=True)
        planes.append((rgb, height))
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out/'rock.npz', shade_a=planes[0][0], z_a=planes[0][1],
             shade_b=planes[1][0], z_b=planes[1][1])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('out', type=Path)
    texture(p.parse_args().out)
