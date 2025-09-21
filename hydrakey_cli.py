import argparse
import os
import requests
from datetime import datetime
from typing import List, Tuple
import random

PRIME = 2**127 - 1
BASE_URL = "http://192.168.29.167"
KEY_FILE = "key_ids.txt"
BASE_PORT = 8100

# --- existing functions (split_secret, recover_secret, etc.) stay same ---


def _eval_polynomial(x: int, coefficients: List[int]) -> int:
    total = 0
    for power, coeff in enumerate(coefficients):
        total += coeff * pow(x, power, PRIME)
    return total % PRIME


def split_secret(secret: int, n: int, k: int) -> List[Tuple[int, int]]:
    if secret >= PRIME:
        raise ValueError("Secret is too large for chosen prime.")
    if k > n:
        raise ValueError("Threshold k cannot be greater than n shares.")

    coefficients = [secret] + [random.randrange(0, PRIME) for _ in range(k - 1)]

    shares = []
    for i in range(1, n + 1):
        x = i
        y = _eval_polynomial(x, coefficients)
        shares.append((x, y))
    return shares


def _lagrange_interpolate(x: int, x_s: List[int], y_s: List[int]) -> int:
    total = 0
    k = len(x_s)
    for i in range(k):
        xi, yi = x_s[i], y_s[i]
        num, den = 1, 1
        for j in range(k):
            if i == j:
                continue
            xj = x_s[j]
            num = (num * (-xj)) % PRIME
            den = (den * (xi - xj)) % PRIME
        inv_den = pow(den, -1, PRIME)
        total += yi * num * inv_den
    return total % PRIME


def recover_secret(shares: List[Tuple[int, int]]) -> int:
    x_s, y_s = zip(*shares)
    return _lagrange_interpolate(0, list(x_s), list(y_s))


def cli():
    parser = argparse.ArgumentParser(
        description="Secret Sharing CLI Tool",
        epilog="Examples:\n"
               "  python tool.py store --secret 123456 --same-group\n"
               "  python tool.py store --pem mykey.pem \n"
               "  python tool.py store --phrase secret.txt \n"
               "  python tool.py get --key-id key_202501010101010101\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # store command
    store_parser = subparsers.add_parser("store", help="Store a secret by splitting into shares")
    group = store_parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--secret", type=int, help="Secret integer to split")
    group.add_argument("--pem", type=str, help="Path to PEM file (secret derived from file size)")
    group.add_argument("--phrase", type=str, help="Path to secret phrase text file")

    store_parser.add_argument("--n", type=int, required=True, help="Total number of shares")
    store_parser.add_argument("--k", type=int, required=True, help="Threshold for reconstruction")
    store_parser.add_argument("--same-group", action="store_true", help="Mark shares as same group")

    # get command
    get_parser = subparsers.add_parser("get", help="Reconstruct secret by key_id")
    get_parser.add_argument("--key-id", type=str, required=True, help="Key ID to fetch from server")

    args = parser.parse_args()

    if args.command == "store":
        # Resolve secret
        if args.secret:
            secret_val = args.secret
        elif args.pem:
            if not os.path.exists(args.pem):
                print(f"[ERR] PEM file not found: {args.pem}")
                return
            with open(args.pem, "rb") as f:
                secret_val = int.from_bytes(f.read(), "big") % PRIME
        elif args.phrase:
            if not os.path.exists(args.phrase):
                print(f"[ERR] Phrase file not found: {args.phrase}")
                return
            with open(args.phrase, "r") as f:
                phrase = f.read().strip()
                secret_val = sum(ord(c) for c in phrase) % PRIME
        else:
            print("[ERR] No secret provided")
            return

        # Split secret
        base_shares = split_secret(secret_val, 5, 3)
        r_count = -1
        key_id = f"key_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"

        for idx, (x, y) in enumerate(base_shares, start=1):
            payload = {
                "key_id": key_id,
                "secret_frag": [[str(x1), str(y1)] for (x1, y1) in split_secret(y, 3, 2)],
                "same_group": args.same_group,
                "x":x
            }
            try:
                r_count+=1
                r = requests.post(f"{BASE_URL}:{BASE_PORT+r_count}/send_base_frag", json=payload)
                print(f"{BASE_URL}:{BASE_PORT+r_count}/send_base_frag")
                print(r)
                print(f"[SEND] {key_id} → {r.status_code} {r.text}")
                if r.status_code == 200:
                    with open(KEY_FILE, "a") as f:
                        f.write(key_id + "\n")
            except Exception as e:
                print(f"[ERR] Failed to send {key_id}: {e}")

    elif args.command == "get":
        try:
            base_fragments = []
            success_nodes = 0

            for i in range(5):
                try:
                    r = requests.get(
                     f"{BASE_URL}:{BASE_PORT+i}/get_base_frag/{args.key_id}",
                     timeout=600
                    )
                    if r.status_code == 200:
                        data = r.json()
                        frags = [(int(x), int(y)) for x, y in data.get("fragments", [])]

                        if len(frags) >= 2:  
                            success_nodes += 1
                            base_fragments.append((data.get("x"),recover_secret(frags[:2])))
                            print(f"[OK] Node {i} returned {len(frags)} fragments")
                        else:
                            print(f"[WARN] Node {i} did not return enough fragments")
                    else:
                        print(f"[ERR] Node {i} → {r.status_code} {r.text}")
                except Exception as e:
                    print(f"[ERR] Node {i} failed: {e}")

            if success_nodes >= 3:
                if len(base_fragments) >= 3:
                    recovered = recover_secret(base_fragments[:3])  
                    print(f"[OK] Recovered secret for {args.key_id}: {recovered}")
                else:
                    print(f"[ERR] Not enough total fragments to reconstruct")
            else:
                print(f"[ERR] Only {success_nodes}/5 nodes provided sufficient fragments")

        except Exception as e:
            print(f"[ERR] Failed to fetch {args.key_id}: {e}")

if __name__ == "__main__":
    cli()
