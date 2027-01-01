from datetime import datetime
from fnmatch import fnmatchcase
from pydantic.dataclasses import dataclass

@dataclass
class CommitLanguage:
    datetime: datetime
    language: str
    additions: int

def map_filenames_to_languages(commit_filenames, file_extensions_to_languages, file_extensions_to_ignore, paths_to_ignore=(), paths_to_ignore_by_repository=None):
    commit_languages = []

    for commit_filename in commit_filenames:
        repository_paths_to_ignore = (paths_to_ignore_by_repository or {}).get(commit_filename.repository, [])
        if is_path_ignored(commit_filename.filename, [*paths_to_ignore, *repository_paths_to_ignore]):
            continue

        split_filename = commit_filename.filename.split(".")

        if split_filename[-1] not in file_extensions_to_ignore:
            filename_to_language_match = None
            for filename, language in file_extensions_to_languages.items():
                if split_filename[-1] == filename:
                    filename_to_language_match = language
            
            if filename_to_language_match is None:
                print(f"Encountered unknown file extension: {split_filename[-1]} in filename: {commit_filename.filename}")

            if filename_to_language_match:
                commit_languages.append(CommitLanguage(commit_filename.datetime, filename_to_language_match, commit_filename.additions))

    return commit_languages

def is_path_ignored(path, paths_to_ignore):
    """Whether any of paths_to_ignore appears in path, comparing whole folder and file names, e.g. "lib" doesn't match "library" """
    path_parts = path.lower().split("/")

    for path_to_ignore in paths_to_ignore:
        ignore_parts = path_to_ignore.lower().strip("/").split("/")
        for start in range(len(path_parts) - len(ignore_parts) + 1):
            if all(fnmatchcase(part, ignore) for part, ignore in zip(path_parts[start:], ignore_parts)):
                return True

    return False
