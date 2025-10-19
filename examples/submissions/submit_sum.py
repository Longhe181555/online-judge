#!/usr/bin/env python3
"""Simple sum solution used for testing the `testing` problem.

Reads two integers (or multiple integers) from stdin and outputs their sum.
This matches the example problem inputs (e.g., "2 3" -> "5").

Usage (locally):
python examples/submissions/submit_sum.py < examples/problems/testing/1.in
"""
import sys

def main():
    data = sys.stdin.read().strip().split()
    if not data:
        print(0)
        return
    try:
        nums = [int(x) for x in data]
    except ValueError:
        # If inputs are not integers, print nothing or exit with error code
        print(0)
        return
    print(sum(nums))

if __name__ == '__main__':
    main()
