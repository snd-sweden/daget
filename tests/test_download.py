import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import daget
from daget.__main__ import main
from daget.exceptions import DestinationError


class DownloadTests(unittest.TestCase):
  def setUp(self):
    tmp = tempfile.TemporaryDirectory()
    self.addCleanup(tmp.cleanup)
    self.dest = Path(tmp.name)
    self.local = self.dest / 'data.txt'
    self.local.write_bytes(b'old')
    self.files = [dict(name='data.txt', size=3, url='data')]
    for name in ('get_redirect_url', 'get_file_list_from_repo', 'download_file'):
      mock = patch('daget.api.' + name)
      setattr(self, name, mock.start())
      self.addCleanup(mock.stop)
    self.get_redirect_url.return_value = 'landing'
    self.get_file_list_from_repo.return_value = self.files
    self.download_file.side_effect = lambda url, path, progress: Path(path).write_bytes(b'new')

  def test_skip_matching_and_download_missing(self):
    self.files.append(dict(name='sub/new.txt', size=3, url='second'))
    seen = []
    result = daget.download('doi', self.dest, on_file=seen.append)
    self.assertEqual([item['skipped'] for item in seen], [True, False])
    self.assertEqual(Path(result[0]['path']).read_bytes(), b'old')
    self.assertEqual((self.dest / 'sub/new.txt').read_bytes(), b'new')
    self.download_file.assert_called_once()

  def test_zero_size_matches(self):
    self.local.write_bytes(b'')
    self.files[0]['size'] = 0
    daget.download('doi', self.dest)
    self.download_file.assert_not_called()

  def test_keep_existing_on_mismatch_or_unknown_size(self):
    for size in (4, None):
      with self.subTest(size=size), self.assertRaises(DestinationError):
        self.files[0]['size'] = size
        daget.download('doi', self.dest)
    self.download_file.assert_not_called()
    self.assertEqual(self.local.read_bytes(), b'old')

  def test_failed_overwrite_preserves_original(self):
    def interrupted(url, path, progress):
      Path(path).write_bytes(b'n')
      raise OSError('interrupted')

    self.download_file.side_effect = interrupted
    with self.assertRaises(OSError):
      daget.download('doi', self.dest, overwrite=True)
    self.assertEqual(self.local.read_bytes(), b'old')
    self.assertEqual(list(self.dest.iterdir()), [self.local])

  def test_incomplete_overwrite_preserves_original(self):
    self.files[0]['size'] = 4
    with self.assertRaises(DestinationError):
      daget.download('doi', self.dest, overwrite=True)
    self.assertEqual(self.local.read_bytes(), b'old')

  def test_new_local_file_during_download_is_not_overwritten(self):
    self.files[0]['name'] = 'second.txt'
    other = self.dest / 'second.txt'

    def concurrent_write(url, path, progress):
      Path(path).write_bytes(b'new')
      other.write_bytes(b'local')

    self.download_file.side_effect = concurrent_write
    with self.assertRaises(DestinationError):
      daget.download('doi', self.dest)
    self.assertEqual(other.read_bytes(), b'local')

  def run_cli(self, *options):
    out = io.StringIO()
    with patch('sys.argv', ['daget', 'doi', str(self.dest), *options]), redirect_stdout(out):
      main()
    return out.getvalue()

  def test_cli_totals_and_overwrite(self):
    output = self.run_cli()
    self.assertIn('skipped', output)
    self.assertIn('0.0B', output)
    self.download_file.assert_not_called()
    self.run_cli('--overwrite')
    self.assertEqual(self.local.read_bytes(), b'new')

  def test_list_only_never_overwrites(self):
    self.assertIn('listed', self.run_cli('--list-only', '--overwrite'))
    self.download_file.assert_not_called()
    self.assertEqual(self.local.read_bytes(), b'old')

  def test_overwrite_empty_file_with_progress(self):
    def empty_download(url, path, progress):
      progress(0, 8192, 0)
      Path(path).write_bytes(b'')

    self.files[0]['size'] = 0
    self.download_file.side_effect = empty_download
    self.run_cli('--overwrite')
    self.assertEqual(self.local.read_bytes(), b'')
