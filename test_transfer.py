import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from transfer import plain_note_text, read_notes


class MarkupTests(unittest.TestCase):
    def test_literal_text(self):
        for text in ('Иван <ivan@example.org>', 'Пользователь <name> готов',
                     'Формула a<b и c>d', '5 < 10, 7 > 2 🐈', 'Код &lt;div&gt;',
                     '  отступ\n\n\n  текст  ', '<text>незакрытый', 'x<b>y'):
            with self.subTest(text=text):
                self.assertEqual(plain_note_text(text), text)

    def test_mixed_content(self):
        source = '<text>Иван <ivan@example.org> &amp; <name> a<b и c>d</text>'
        self.assertEqual(plain_note_text(source), 'Иван <ivan@example.org> & <name> a<b и c>d')

    def test_breaks(self):
        for source, expected in [
            ('<text>А</text><paragraph>Б</paragraph>', 'А\nБ'),
            ('<p>А<br><br/>Б</p>', 'А\n\nБ'),
            ('<p>А</p><p></p><p>Б</p>', 'А\n\nБ'),
            ('<text>А\r\n\r\nБ</text>', 'А\n\nБ'),
            ('<p>А</p>\n<p>Б</p>', 'А\nБ'),
            ('<div>А &amp; Б<br>В</div>', 'А & Б\nВ'),
            ('<b>&lt;text&gt;</b>', '<text>'),
        ]:
            with self.subTest(source=source):
                self.assertEqual(plain_note_text(source), expected)

    def test_lists(self):
        for source, expected in [
            ('<ul><li>А</li><li>Б</li></ul>', '• А\n• Б'),
            ('<bullet><text>Пункт</text></bullet>', '• Пункт'),
            ('<checkbox checked="true">Купить</checkbox>', '[x] Купить'),
            ("<checkbox checked='false'>Купить</checkbox>", '[ ] Купить'),
            ('<checkbox checked="1"/><text>А</text><checkbox/><text>Б</text>', '[x] А\n[ ] Б'),
            ('<input type="checkbox" checked>Готово', '[x] Готово'),
            ('<checkbox checked=true/>Готово', '[x] Готово'),
        ]:
            with self.subTest(source=source):
                self.assertEqual(plain_note_text(source), expected)

    def test_import(self):
        with TemporaryDirectory() as folder:
            p = Path(folder) / 'sample.json'
            notes = [dict(id=str(i), title='Тест', content=f'<text>{i} 🐈</text>') for i in range(300)]
            def save():
                p.write_text(json.dumps(dict(format='mi-text-1', complete=True, errors=[],
                                             expected=len(notes), notes=notes)), encoding='utf8')
            save()
            self.assertEqual(read_notes(p), {str(i): f'Тест\n\n{i} 🐈' for i in range(300)})
            self.assertEqual(read_notes(p, raw=True)['0'], 'Тест\n\n<text>0 🐈</text>')
            notes[100].update(title='', content='<text></text>')
            save()
            with self.assertRaisesRegex(ValueError, '№ 101'):
                read_notes(p)


class LanguageTests(unittest.TestCase):
    def test_catalog(self):
        import transfer as t
        for key, (ru, en) in t.MESSAGES.items():
            with self.subTest(key=key):
                self.assertTrue(ru and en)
                self.assertEqual(ru.count('%s'), en.count('%s'))
                self.assertNotRegex(en, '[а-яА-ЯёЁ]')

    def test_language_switch(self):
        import transfer as t
        from unittest.mock import patch
        try:
            root = t.tk.Tk()
        except t.tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        self.addCleanup(root.destroy)
        with TemporaryDirectory() as folder, patch.object(t, 'LANG_FILE', Path(folder)/'language.txt'), patch.object(t, 'LANG', 'ru'):
            with patch.object(t, 'windows_ui_language_id', return_value=0x0419):
                app = t.App(root)
            self.assertEqual(app.language.get(), 'Русский')
            app.notes = {'1': 'Привет, world!', '2': 'Hello'}
            app.state = {'1': '✓'}
            app.plan = ('device', 'list')
            app.refresh()
            for index, code in [(1,'en'), (0,'ru')]:
                app.language.current(index)
                app.switch()
                self.assertEqual(t.read_language(), code)
                self.assertEqual(app.lst.curselection(), (1,))
                self.assertEqual(app.txt.get('1.0','end-1c'), 'Hello')
                self.assertEqual(app.plan, ('device', 'list'))
                self.assertEqual(app.status.cget('text'), t.MESSAGES['summary'][index] % (1,2))
                for widget,key in app.bindings:
                    self.assertEqual(widget.cget('text'), t.MESSAGES[key][index])
                with self.assertRaisesRegex(ValueError, 'Incomplete' if index else 'Копия'):
                    read_notes(self.sample(folder))

    @staticmethod
    def sample(folder):
        path = Path(folder)/'invalid.json'
        path.write_text('{}')
        return path

    def test_first_run_and_saved_language(self):
        import transfer as t
        from unittest.mock import patch
        with TemporaryDirectory() as folder, patch.object(t, 'LANG_FILE', Path(folder)/'language.txt'):
            for code, expected in [(0x0419,'ru'), (0x0819,'ru'), (0x0409,'en'),
                                   (0x0411,'en'), (0x0422,'en'), (0,'en'), (None,'en')]:
                with self.subTest(code=code), patch.object(t, 'windows_ui_language_id', return_value=code):
                    t.LANG_FILE.unlink(missing_ok=True)
                    self.assertEqual(t.read_language(), expected)
                    self.assertEqual(t.LANG_FILE.read_text(), expected)
                with patch.object(t, 'windows_ui_language_id', side_effect=AssertionError):
                    self.assertEqual(t.read_language(), expected)
                    t.save_language('en' if expected=='ru' else 'ru')
                    self.assertNotEqual(t.read_language(), expected)
            t.LANG_FILE.write_text('invalid')
            with patch.object(t, 'windows_ui_language_id', side_effect=OSError):
                self.assertEqual(t.read_language(), 'en')
