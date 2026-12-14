"""Strong's dictionary text (pure functions; no site or database needed)."""

import unittest

from truth_of_bible.strongs import entries as E


class EntriesTest(unittest.TestCase):
	def test_codes(self):
		self.assertEqual(E.normal_code("h0026"), "H26")
		self.assertEqual(E.normal_code(" G26 "), "G26")
		for bad in ("X1", "H", "", None, "H1; drop table"):
			self.assertIsNone(E.normal_code(bad))

	def test_shipped_file(self):
		self.assertIn("love", E.get("G26")[0])
		self.assertIsNone(E.get("H99999"))
		self.assertTrue(all(g and m for g, m in E._entries.values()))
		self.assertGreater(len(E._entries), 14000)

	def test_nested_lists_keep_their_levels(self):
		gloss, meaning = E.parse("<p><strong>BDB Definition</strong>:</p><ol><li>(plural)<ol><li>rulers</li><li>gods</li></ol></li><li>God</li></ol><p>Origin: x</p>")
		self.assertEqual(gloss, "rulers")
		self.assertEqual(meaning, "(plural)\n  rulers\n  gods\nGod")


if __name__ == "__main__":
	unittest.main()
