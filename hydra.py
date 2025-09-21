import random
from typing import List, Tuple

PRIME = 2**127 - 1  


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

if __name__ == "__main__":
    secret1 = 123456789
    n1, k1 = 5, 3  
    base_shares1 = split_secret(secret1, n1, k1)

    hierarchy1 = {}
    children_pool = {}  
    child_counter = 1

    for idx, (x, y) in enumerate(base_shares1, start=1):
        base_name = f"B1_{idx}"
        child_shares = split_secret(y, 3, 2)

        children = []
        for (cx, cy) in child_shares:
            child_name = f"C{child_counter}"
            child_counter += 1
            children_pool[child_name] = (cx, cy)
            children.append((child_name, (cx, cy)))

        hierarchy1[base_name] = children

    print("First secret hierarchy:")
    for bnode, children in hierarchy1.items():
        print(f"{bnode}: {children}")


    recovered1 = recover_secret(base_shares1[:3])
    print("\nRecovered first secret:", recovered1)
 


