import os
import tempfile
from daget.utils import get_redirect_url, download_file
from daget.repos import get_file_list_from_repo
from daget.exceptions import DestinationError, RepoError

def list_files(url):
  """Return [{'name', 'url', 'size'}, ...] for a DOI or landing page url."""
  return get_file_list_from_repo(get_redirect_url(url))

def download(url, destination, list_only=False, on_start=None, on_file=None, progress=None,
             *, overwrite=False):
  """Download a dataset, skipping existing files with a known matching size.

  Returns the file list with 'path' and 'skipped' keys. Set overwrite=True
  to replace existing files, including those of different or unknown size.
  on_start(landing_page, destination) and on_file(file) are optional callbacks,
  progress is a urllib reporthook (block_num, block_size, total_size).
  """
  landing_page = get_redirect_url(url)
  destination = os.path.realpath(destination)

  if os.path.exists(destination) and not os.path.isdir(destination):
    raise DestinationError(f'{destination} is not a directory')
  os.makedirs(destination, exist_ok=True)

  if on_start:
    on_start(landing_page, destination)

  files = get_file_list_from_repo(landing_page)

  for file in files:
    target = os.path.abspath(os.path.join(destination, file['name']))
    path = os.path.realpath(target)
    # file names come from the remote repository, keep them inside destination
    if not path.startswith(destination + os.sep):
      raise RepoError(f"unsafe file name {file['name']!r}")
    if os.path.normcase(target) != os.path.normcase(path):
      raise DestinationError(f'Refusing to follow a link for {target}')
    file['path'] = path
    file['skipped'] = False

    if not list_only and os.path.exists(path):
      if not os.path.isfile(path):
        raise DestinationError(f'{path} is not a regular file')
      if not overwrite:
        if file.get('size') != os.path.getsize(path):
          raise DestinationError(f'{path} has a different or unknown size. Use --overwrite to replace it.')
        file['skipped'] = True

    if on_file:
      on_file(file)
    if not list_only and not file['skipped']:
      parent = os.path.dirname(path)
      os.makedirs(parent, exist_ok=True)
      # Interrupted downloads must not leave a partial file at the final path.
      with tempfile.TemporaryDirectory(dir=parent) as staging:
        partial = os.path.join(staging, 'download')
        download_file(file['url'], partial, progress)
        if file.get('size') is not None and os.path.getsize(partial) != file['size']:
          raise DestinationError(f'Downloaded size does not match metadata for {path}')
        if overwrite:
          os.replace(partial, path)
        else:
          # Publish without clobbering a file created during the transfer.
          try:
            if os.name == 'nt':
              os.rename(partial, path)
            else:
              os.link(partial, path)
          except FileExistsError as err:
            raise DestinationError(f'{path} appeared during download') from err

  return files
