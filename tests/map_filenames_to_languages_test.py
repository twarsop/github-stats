from github_repository import CommitFilename
from map import *
import pytest

def test_commit_filenames_empty_returns_empty():
    commit_languages = map_filenames_to_languages([], {}, [])
    
    assert commit_languages == []

def test_file_extensions_to_languages_empty_returns_empty():
    commit_filenames = [CommitFilename(datetime="2021-01-01T00:00:00Z", filename="test.py", additions=1)]
    
    commit_languages = map_filenames_to_languages(commit_filenames, {}, [])
    
    assert commit_languages == []

def test_commit_filename_extension_exists_in_file_extensions_to_languages_returns_commit_language():
    commit_filenames = [CommitFilename(datetime="2021-01-01T00:00:00Z", filename="test.py", additions=1)]
    
    commit_languages = map_filenames_to_languages(commit_filenames, {"py": "Python"}, [])
    
    assert commit_languages == [CommitLanguage(datetime="2021-01-01T00:00:00Z", language="Python", additions=1)]

def test_commit_filename_extension_does_not_exist_in_file_extensions_to_languages_returns_empty():
    commit_filenames = [CommitFilename(datetime="2021-01-01T00:00:00Z", filename="test.py", additions=1)]
    
    commit_languages = map_filenames_to_languages(commit_filenames, {"cs": "C#"}, [])
    
    assert commit_languages == []

def test_commit_filename_extension_exists_in_file_extensions_to_ignore_returns_empty():
    commit_filenames = [CommitFilename(datetime="2021-01-01T00:00:00Z", filename="test.py", additions=1)]
    
    commit_languages = map_filenames_to_languages(commit_filenames, {"py": "Python"}, ["py"])
    
    assert commit_languages == []

@pytest.mark.parametrize("path, path_to_ignore, expected", [
    ("src/wwwroot/lib/jquery/jquery.js", "wwwroot/lib", True),
    ("WebApp/wwwroot/Lib/jquery.js", "wwwroot/lib", True),
    ("build/index.html", "build/", True),
    ("src/app.min.js", "*.min.js", True),
    ("tasks/1 - port/input/a.py", "tasks/*/input", True),
    ("tasks/1 - port/results/input.py", "tasks/*/input", False),
    ("tasks/a/b/input/a.py", "tasks/*/input", False),
    ("src/wwwroot/js/site.js", "wwwroot/lib", False),
    ("src/library/a.py", "lib", False),
    ("previous-versions.html", "previous-versions", False),
    ("lib", "wwwroot/lib", False),
])
def test_is_path_ignored(path, path_to_ignore, expected):
    assert is_path_ignored(path, [path_to_ignore]) == expected

def test_paths_to_ignore_by_repository_only_apply_to_that_repository():
    commit_filenames = [
        CommitFilename(datetime="2021-01-01T00:00:00Z", filename="examples/a.py", additions=1, repository="one"),
        CommitFilename(datetime="2021-01-01T00:00:00Z", filename="examples/a.py", additions=2, repository="two"),
        CommitFilename(datetime="2021-01-01T00:00:00Z", filename="build/a.py", additions=3, repository="two"),
    ]

    commit_languages = map_filenames_to_languages(commit_filenames, {"py": "Python"}, [], ["build"], {"one": ["examples"]})

    assert [commit.additions for commit in commit_languages] == [2]
