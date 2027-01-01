# github-stats

[![Unit Tests](https://github.com/twarsop/github-stats/actions/workflows/python-app.yml/badge.svg)](https://github.com/twarsop/github-stats/actions/workflows/python-app.yml)

A python script for calculating stats about the languages committed in github repos. Specifically, the percentage of additions made to an account's github repos per lanaguage aggregated by year and per language for all time.

## Example Output

```
{
    "all_time_language_stats": [
        {
            "language": "Python",
            "additions": 210052,
            "percentage": 48.82534384290499
        },
        {
            "language": "CSS",
            "additions": 86686,
            "percentage": 20.149647498553037
        },
        {
            "language": "JS",
            "additions": 62630,
            "percentage": 14.557972715713918
        },
        ...
    ],
    "yearly_language_stats": [
        {
            "year": 2023,
            "total_additions": 2302,
            "language_stats": [
                {
                    "language": "C#",
                    "additions": 1574,
                    "percentage": 68.375325803649
                },
                {
                    "language": "CSHTML",
                    "additions": 257,
                    "percentage": 11.164205039096437
                },
                ....
            ]
        },
        {
            "year": 2024,
            "total_additions": 404333,
            "language_stats": [
                {
                    "language": "Python",
                    "additions": 163743,
                    "percentage": 40.49706553756434
                },
                {
                    "language": "CSS",
                    "additions": 129517,
                    "percentage": 32.032260537725094
                },
                ....
            ]
        }
    ]
}
```

## Config

The file `src/config.json` contains some config for the main script. Namely:
1. `file_extensions_to_languages`: a dictionary of file extensions to languages, e.g. `"cs": "C#"`
2. `file_extensions_to_ignore`: file extensions that appear in this array will not be included in the aggregated stats returned by the script
3. `additional_authors`: commits by the `github_username` passed to the script are always counted, commits by anyone else are only counted if their GitHub username or commit email is in this array. Remove the Claude entries to leave out commits authored by Claude. Commits you authored with Claude as a co-author count as yours either way
4. `paths_to_ignore`: files and folders to leave out in every repo, e.g. third-party libraries and build output
5. `paths_to_ignore_by_repository`: the same, but only for the named repo, e.g. `"scaffss": ["examples"]`

Anything you don't want to commit, such as the names of private repos, can go in an optional `src/config.local.json` file, which git ignores. It has the same format as `src/config.json` but only needs the settings you want to add to, and its entries are combined with the ones in `src/config.json`, e.g.

```
{
    "paths_to_ignore_by_repository": {
        "my-private-repo": ["some/folder"]
    }
}
```

Ignored paths match anywhere in a file's path, ignoring case. They match whole names, so `lib` doesn't match `library`, and `*` can be used as a wildcard within a name, e.g. `*.min.js` or `tasks/*/input`.

Merge commits are never counted, because they repeat the additions of the commits being merged.

## Running Locally

### `.env`

You need to add a `.env` file in the root directory which needs to contain a `token` environment variable set to a fine-grained access token you have created. So the contents of this file will look like the following:

```
token=github_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### Script and `Makefile`

The main entry point for the code is the `src/github_stats.py` script which has following arguments:
1. `github_username` (`-u`) (required)
2. `commits_since_date` (`-s`) (required)
3. `commits_until_date` (`-t`) (required)
4. `file_output` (`-f`) (optional)
5. `descending_years` (`-d`) (optional): order the yearly stats with the most recent year first, instead of the oldest first

There is included in the root of this repo a `Makefile` which contains a `run` receipe that will: set the env variable from `.env` and execute `src/github_stats.py` with the arguments predfined. But if you are using this `Makefile` from this repo you will need to update the arguments provided to the script as it will currently have my arguments set.

### Rate Limits and Caching

GitHub allows 60 requests an hour without a token and 5,000 with one, and the script makes at least one request per commit. To stay within this:
1. The files changed in each commit are cached in `.cache/`, so each commit is only fetched once. It is safe to delete this folder, the next run will just be slower
2. If a rate limit is hit then the script waits until GitHub allows requests again and carries on
3. If the token can't read one of the repos then that repo is skipped and a warning is printed
4. If a request fails for any other reason the script stops with an error instead of returning incomplete stats. Commits fetched so far stay in the cache

### `pipenv`

If don't have `pipenv`:

```
brew install pipenv
```

```
pipenv shell # To activate pipenv
exit # deactivate and quit
pipenv install <libraryName> # install a library
```

### Run the Script

```
pipenv shell
make run
```

(Only need to execute `pipenv shell` if it's not already activated)

While it runs, a status bar shows the percentage complete and what the script is currently doing. There are two steps, each going from 0 to 100%: listing the commits in each repo, then reading the files changed in each commit.

### Run the Unit Tests

```
pipenv shell
pytest
```

(Only need to execute `pipenv shell` if it's not already activated)