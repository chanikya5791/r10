"""Black-box RPC tests; no server code, mocks or copied proto."""
import json
import os
import subprocess
import unittest

RPC = "quote.v1.QuoteService/GetQuote"

def call(sku, quantity):
    return subprocess.run(
        [os.environ.get("GRPCURL", "grpcurl"), "-plaintext", "-max-time", "5",
         "-d", json.dumps({"sku": sku, "quantity": quantity}),
         os.environ.get("QUOTE_ADDR", "127.0.0.1:50059"), RPC],
        capture_output=True, text=True, timeout=8, check=False,
    )

class QuoteContract(unittest.TestCase):
    def test_two_skus_and_boundaries(self):
        for sku, quantity, unit in [("sku-1", 1, 1299), ("sku-2", 100, 2499)]:
            with self.subTest(sku=sku):
                result = call(sku, quantity)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {
                    "sku": sku, "quantity": quantity, "unitPriceCents": unit,
                    "totalCents": quantity * unit, "currency": "USD"
                })

    def test_unknown_sku(self):
        result = call("missing", 1)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Code: NotFound", result.stderr)

    def test_out_of_range(self):
        for quantity in [0, 101]:
            with self.subTest(quantity=quantity):
                result = call("sku-1", quantity)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Code: InvalidArgument", result.stderr)

if __name__ == "__main__":
    unittest.main(verbosity=2)
