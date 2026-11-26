import tempfile
import unittest
from pathlib import Path

from projects.p1_research_agent.knowledge import KnowledgeBase


class KnowledgeBaseTests(unittest.TestCase):
    def test_add_duplicate_and_related_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            kb = KnowledgeBase(Path(folder))
            first = kb.add("RAG 切块", "按标题切块，并保留重叠窗口。")
            duplicate = kb.add("RAG 切块", "按标题切块，并保留重叠窗口。")
            related = kb.add("RAG 检索", "检索时使用标题信息。")
            self.assertEqual(first["status"], "added")
            self.assertEqual(duplicate["status"], "duplicate")
            self.assertEqual(related["status"], "added")
            self.assertEqual(len(kb.list_notes()), 2)
            self.assertEqual(first["topic"], related["topic"])
            self.assertIn(related["id"], kb.list_notes()[0]["related"])

    def test_update_keeps_previous_version_and_refreshes_document(self):
        with tempfile.TemporaryDirectory() as folder:
            kb = KnowledgeBase(Path(folder))
            note = kb.add("RAG 切块", "旧笔记")
            updated = kb.update(note["id"], "RAG 切块", "按标题切块并记录来源")
            self.assertEqual(updated["version"], 2)
            self.assertEqual(kb.list_notes()[0]["history"][0]["content"], "旧笔记")
            self.assertIn("记录来源", (Path(folder) / f"user__{note['id']}.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
