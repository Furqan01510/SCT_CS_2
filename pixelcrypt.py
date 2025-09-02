#!/usr/bin/env python3
"""
pixelcrypt.py

Simple image encryption tool using pixel manipulation.

Dependencies:
- Pillow (PIL)
- numpy

Install:
    pip install pillow numpy
"""

from __future__ import annotations
import argparse
import hashlib
import sys
from typing import Tuple

import numpy as np
from PIL import Image

def derive_seed_bytes(passphrase: str, tag: str = "default") -> int:
    """
    Derive a deterministic integer seed from passphrase and tag using SHA-256.
    Returns a 64-bit integer (fits numpy RNG seeding).
    """
    if isinstance(passphrase, str):
        passphrase = passphrase.encode("utf-8")
    h = hashlib.sha256()
    h.update(passphrase)
    h.update(tag.encode("utf-8"))
    digest = h.digest()
    # convert first 8 bytes to int (big-endian)
    seed = int.from_bytes(digest[:8], "big")
    return seed


def load_image_as_array(path: str) -> Tuple[np.ndarray, str]:
    """
    Loads image and returns (array, mode).
    array shape: (H, W, C) where C is 3 (RGB) or 4 (RGBA)
    Mode returned: 'RGB' or 'RGBA' etc.
    """
    img = Image.open(path).convert("RGBA")  # normalize to RGBA for simpler handling
    arr = np.array(img)  # uint8
    # Convert to 3-channel if alpha isn't used? Keep RGBA to preserve alpha.
    return arr, img.mode


def save_array_as_image(arr: np.ndarray, path: str) -> None:
    """
    Saves a uint8 numpy array as an image.
    arr expected shape: (H, W, C) with C == 4 (RGBA) or C == 3 (RGB).
    """
    # If array is uint8, PIL can handle it.
    img = Image.fromarray(arr)
    img.save(path)

def permute_pixels(rng: np.random.Generator, pixel_arr: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Permute the pixels deterministically using rng.
    Input pixel_arr shape: (N, 3) or (N, 4)
    Returns: permuted_pixels, permutation_indices
    """
    n = pixel_arr.shape[0]
    perm = rng.permutation(n)  
    permuted = pixel_arr[perm]
    return permuted, perm


def invert_permutation(permuted_arr: np.ndarray, perm: np.ndarray) -> np.ndarray:
    """
    Invert permutation: given perm such that permuted = original[perm],
    recover original.
    """
    n = perm.shape[0]
    orig = np.empty_like(permuted_arr)
    orig[perm] = permuted_arr
    return orig


def keystream_bytes(rng: np.random.Generator, length: int) -> np.ndarray:
    """
    Produce `length` bytes (0-255) as a uint8 numpy array from rng.
    """
    return rng.integers(0, 256, size=length, dtype=np.uint8)


def apply_xor(pixel_bytes: np.ndarray, ks: np.ndarray) -> np.ndarray:
    """
    XOR pixel_bytes with keystream ks (both 1D uint8 arrays same length).
    """
    return np.bitwise_xor(pixel_bytes, ks)


def apply_add(pixel_bytes: np.ndarray, ks: np.ndarray) -> np.ndarray:
    """
    Add keystream modulo 256.
    """

    return (pixel_bytes + ks).astype(np.uint8)



def encrypt_image(
    input_path: str,
    output_path: str,
    passphrase: str,
    method: str = "perm_xor",
    preserve_alpha: bool = True,
) -> None:
    """
    method options:
      - 'perm'        : only permutation
      - 'xor'         : only xor
      - 'add'         : only add mod 256
      - 'perm_xor'    : permutation then xor (recommended)
      - 'perm_add'    : permutation then add
    """
    arr_rgba, _ = load_image_as_array(input_path) 
    h, w, c = arr_rgba.shape
    if c != 4:
        raise RuntimeError("unexpected channel count; internal assumption failed")

    # Separate alpha if we want to preserve it unchanged
    if preserve_alpha:
        alpha = arr_rgba[:, :, 3].copy()
        rgb = arr_rgba[:, :, :3].copy()
    else:
        alpha = None
        rgb = arr_rgba[:, :, :3].copy()

    # Flatten pixels to shape (N, 3)
    flat = rgb.reshape(-1, 3)
    n_pixels = flat.shape[0]

    # RNGs: distinct deterministic seeds for permutation and keystream
    seed_perm = derive_seed_bytes(passphrase, tag="perm")
    seed_ks = derive_seed_bytes(passphrase, tag="ks")

    rng_perm = np.random.default_rng(seed_perm)
    rng_ks = np.random.default_rng(seed_ks)

    # Start transformation according to method
    transformed = flat.copy()

    # 1) Permutation stage (if requested)
    if method.startswith("perm"):
        transformed, perm = permute_pixels(rng_perm, transformed)
    else:
        perm = None

    # 2) Value operation stage (if requested)
    if method.endswith("xor"):
        # create keystream for all bytes: 3 bytes per pixel
        ks = keystream_bytes(rng_ks, n_pixels * 3).reshape(n_pixels, 3)
        transformed = apply_xor(transformed, ks)
    elif method.endswith("add"):
        ks = keystream_bytes(rng_ks, n_pixels * 3).reshape(n_pixels, 3)
        transformed = apply_add(transformed, ks)
    else:
        ks = None

    # Reconstruct image array
    new_rgb = transformed.reshape(h, w, 3)
    if preserve_alpha and alpha is not None:
        new_rgba = np.dstack([new_rgb, alpha])
    else:
        # If alpha wasn't preserved, create full opaque alpha
        new_rgba = np.dstack([new_rgb, np.full((h, w), 255, dtype=np.uint8)])

    save_array_as_image(new_rgba.astype(np.uint8), output_path)
    print(f"[+] Encrypted saved to {output_path}")


def decrypt_image(
    input_path: str,
    output_path: str,
    passphrase: str,
    method: str = "perm_xor",
    preserve_alpha: bool = True,
) -> None:
    arr_rgba, _ = load_image_as_array(input_path)
    h, w, c = arr_rgba.shape
    if c != 4:
        raise RuntimeError("unexpected channel count; internal assumption failed")

    if preserve_alpha:
        alpha = arr_rgba[:, :, 3].copy()
        rgb = arr_rgba[:, :, :3].copy()
    else:
        alpha = None
        rgb = arr_rgba[:, :, :3].copy()

    flat = rgb.reshape(-1, 3)
    n_pixels = flat.shape[0]

    seed_perm = derive_seed_bytes(passphrase, tag="perm")
    seed_ks = derive_seed_bytes(passphrase, tag="ks")

    rng_perm = np.random.default_rng(seed_perm)
    rng_ks = np.random.default_rng(seed_ks)

    transformed = flat.copy()


    # 1) inverse value operation
    if method.endswith("xor"):
        ks = keystream_bytes(rng_ks, n_pixels * 3).reshape(n_pixels, 3)
        # XOR is its own inverse
        transformed = apply_xor(transformed, ks)
    elif method.endswith("add"):
        ks = keystream_bytes(rng_ks, n_pixels * 3).reshape(n_pixels, 3)
        # subtraction modulo 256: add with (256 - ks)
        inv_ks = ((256 - ks) % 256).astype(np.uint8)
        transformed = apply_add(transformed, inv_ks)
    else:
        ks = None

    # 2) inverse permutation
    if method.startswith("perm"):

        perm = rng_perm.permutation(n_pixels)
       
        orig = np.empty_like(transformed)
        orig[perm] = transformed
        transformed = orig

    # Reconstruct and save
    new_rgb = transformed.reshape(h, w, 3)
    if preserve_alpha and alpha is not None:
        new_rgba = np.dstack([new_rgb, alpha])
    else:
        new_rgba = np.dstack([new_rgb, np.full((h, w), 255, dtype=np.uint8)])

    save_array_as_image(new_rgba.astype(np.uint8), output_path)
    print(f"[+] Decrypted saved to {output_path}")


def parse_args():
    p = argparse.ArgumentParser(description="Simple pixel-based image encryptor (educational).")
    p.add_argument("action", choices=["encrypt", "decrypt"], help="encrypt or decrypt")
    p.add_argument("--in", "-i", dest="input", required=True, help="Input image path")
    p.add_argument("--out", "-o", dest="output", required=True, help="Output image path")
    p.add_argument("--key", "-k", dest="key", required=True, help="Passphrase / key")
    p.add_argument(
        "--method",
        "-m",
        dest="method",
        default="perm_xor",
        choices=["perm", "xor", "add", "perm_xor", "perm_add"],
        help="Operation method (default: perm_xor). perm = permutation only; xor/add = value op only; perm_xor/perm_add combine both.",
    )
    p.add_argument("--no-alpha", dest="preserve_alpha", action="store_false", help="Do NOT preserve alpha channel (force opaque).")
    return p.parse_args()


def main():
    args = parse_args()
    action = args.action
    infile = args.input
    outfile = args.output
    key = args.key
    method = args.method
    preserve_alpha = args.preserve_alpha

    try:
        if action == "encrypt":
            encrypt_image(infile, outfile, key, method=method, preserve_alpha=preserve_alpha)
        else:
            decrypt_image(infile, outfile, key, method=method, preserve_alpha=preserve_alpha)
    except Exception as e:
        print(f"[!] Error: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
