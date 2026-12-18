
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__),"..","..","python"))
from core import Core, evaluate_python, infix_to_postfix
EXE=os.path.join(os.path.dirname(__file__),"..","build","text_editor_core.exe" if os.name=="nt" else "text_editor_core")
class TestTopic6(unittest.TestCase):
    def setUp(self): self.c=Core(EXE); self.c.set_text("hello\nworld")
    def tearDown(self): self.c.close()
    def test_01_set_get(self): self.assertEqual(self.c.get_text(),"hello\nworld")
    def test_02_insert(self): self.c.insert(5,"!"); self.assertEqual(self.c.get_text(),"hello!\nworld")
    def test_03_delete(self): self.c.delete(0,2); self.assertEqual(self.c.get_text(),"llo\nworld")
    def test_04_undo_insert(self): self.c.insert(0,"X"); self.c.undo(); self.assertEqual(self.c.get_text(),"hello\nworld")
    def test_05_redo_insert(self): self.c.insert(0,"X"); self.c.undo(); self.c.redo(); self.assertEqual(self.c.get_text(),"Xhello\nworld")
    def test_06_replace(self): self.assertEqual(self.c.replace("o","0"),2); self.assertEqual(self.c.get_text(),"hell0\nw0rld")
    def test_07_brackets_ok(self): self.assertTrue(self.c.brackets("a[(b+c)]")[0])
    def test_08_brackets_bad(self): self.assertFalse(self.c.brackets("(]")[0])
    def test_09_calc_precedence(self): self.assertAlmostEqual(self.c.calc("2+3*4"),14)
    def test_10_calc_power_right_associative(self): self.assertAlmostEqual(self.c.calc("2^3^2"),512)
    def test_11_calc_function(self): self.assertAlmostEqual(self.c.calc("sin(0)"),0,places=8)
    def test_12_python_baseline(self): self.assertAlmostEqual(evaluate_python("2+3*4"),14)
    def test_13_variable(self): self.assertAlmostEqual(self.c.calc("x^2+1",{"x":3}),10)
    def test_14_division_by_zero(self):
        with self.assertRaises(Exception): self.c.calc("5/0")
    def test_15_unknown_variable(self):
        with self.assertRaises(Exception): self.c.calc("unknown+1")
    def test_16_empty_replace(self): self.assertEqual(self.c.replace("","x"),0)
    def test_17_insert_out_of_range(self):
        with self.assertRaises(Exception): self.c.insert(999,"x")
    def test_18_delete_out_of_range(self):
        with self.assertRaises(Exception): self.c.delete(999,1)
    def test_19_bracket_empty(self): self.assertTrue(self.c.brackets("")[0])
    def test_20_python_postfix(self): self.assertEqual(infix_to_postfix("2+3*4"),["2","3","4","*","+"])
    def test_21_python_function(self): self.assertAlmostEqual(evaluate_python("sin(0)+sqrt(9)"),3)
    def test_22_python_variable(self): self.assertAlmostEqual(evaluate_python("x^2+1",{"x":3}),10)
    def test_23_multiline_insert_and_undo_redo(self):
        self.c.set_text("abcd")
        self.c.insert(2, "X\\nY")
        self.assertEqual(self.c.get_text(), "abX\\nYcd")
        self.assertTrue(self.c.undo())
        self.assertEqual(self.c.get_text(), "abcd")
        self.assertTrue(self.c.redo())
        self.assertEqual(self.c.get_text(), "abX\\nYcd")

    def test_24_delete_newline_merges_lines(self):
        self.c.set_text("abc\\ndef")
        self.c.delete(3, 1)
        self.assertEqual(self.c.get_text(), "abcdef")
        self.assertTrue(self.c.undo())
        self.assertEqual(self.c.get_text(), "abc\\ndef")

    def test_25_replace_across_multiple_lines(self):
        self.c.set_text("one\\ntwo\\nthree")
        self.c.edit(2, 6, "X\\nY")
        self.assertEqual(self.c.get_text(), "onX\\nYthree")
        self.assertTrue(self.c.undo())
        self.assertEqual(self.c.get_text(), "one\\ntwo\\nthree")

    def test_26_unicode_edit_uses_utf8_byte_offsets(self):
        self.c.set_text("xin chào")
        self.c.edit(len("xin ".encode("utf-8")), len("chào".encode("utf-8")), "bạn")
        self.assertEqual(self.c.get_text(), "xin bạn")
        self.assertTrue(self.c.undo())
        self.assertEqual(self.c.get_text(), "xin chào")

if __name__=="__main__":unittest.main(verbosity=2)
