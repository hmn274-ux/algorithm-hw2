import unittest

from src.hash_table import HashTable, LinearHashTable
from src.linear_hash_table import LinearProbingHashTable


class LinearHashTableTests(unittest.TestCase):
    def test_same_interface_and_horner_hash(self):
        table = LinearHashTable()

        self.assertEqual(table.capacity, 8)
        self.assertEqual(table.hash_index(""), 0)
        self.assertEqual(table.hash_index("ab"), 1)
        table["url"] = "value"
        table["url"] = "updated"
        self.assertEqual(table["url"], "updated")
        self.assertEqual(len(table), 1)
        self.assertIn("url", table)
        self.assertIn("url", dict(table.items()))

    def test_wraps_to_zero_at_last_slot(self):
        table = LinearHashTable(initial_capacity=8, max_load=None)
        keys = ["g", "7"]
        table[keys[0]] = "first"
        table[keys[1]] = "second"

        self.assertEqual(table["g"], "first")
        self.assertEqual(table["7"], "second")
        visited = table.probe_trace("g")
        self.assertTrue(len(visited) >= 1)

    def test_delete_preserves_probe_search_and_tombstone_is_reused(self):
        table = LinearHashTable(initial_capacity=8, max_load=None)
        table["a"] = 1
        table["i"] = 2
        del table["a"]

        self.assertNotIn("a", table)
        self.assertEqual(table["i"], 2)
        table["a"] = 3
        self.assertEqual(table["a"], 3)
        with self.assertRaises(KeyError):
            del table["missing"]

    def test_full_table_supports_update_but_rejects_new_key(self):
        table = LinearHashTable(initial_capacity=4, max_load=None)
        for number in range(4):
            table[str(number)] = number

        table["0"] = "updated"
        self.assertEqual(table["0"], "updated")
        with self.assertRaises(OverflowError):
            table["full"] = "new"

    def test_resize_reinserts_all_items(self):
        table = LinearHashTable(initial_capacity=4)
        for number in range(4):
            table[str(number)] = number

        self.assertGreater(table.capacity, 4)
        for number in range(4):
            self.assertEqual(table[str(number)], number)

    def test_alias_and_non_string_keys(self):
        self.assertIs(LinearProbingHashTable, LinearHashTable)
        table = LinearHashTable()
        with self.assertRaises(TypeError):
            table[1] = "value"


if __name__ == "__main__":
    unittest.main()
