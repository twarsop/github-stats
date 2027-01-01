from aggregate import aggregate_stats
import argparse
from github_repository import get_commit_filenames, GitHubApiError
from map import map_filenames_to_languages
import json
import sys
from pydantic.json import pydantic_encoder

if __name__ == "__main__":    
    parser = argparse.ArgumentParser()
    parser.add_argument("-u", "--github_username", type=str, required=True)
    parser.add_argument("-s", "--commits_since_date", type=str, required=True)
    parser.add_argument("-t", "--commits_until_date", type=str, required=True)
    parser.add_argument("-f", "--file_output", type=str, required=False)
    parser.add_argument("-d", "--descending_years", action="store_true", help="order the yearly stats with the most recent year first")
    args = parser.parse_args()

    config = None
    with open("config.json", "r") as file:
        config = json.load(file)

    if config:
        try:
            commit_filenames = get_commit_filenames(args.github_username, args.commits_since_date, args.commits_until_date, config["additional_authors"])
        except GitHubApiError as error:
            sys.exit(f"Failed to get commits, no stats were produced. {error}")

        commit_languages = map_filenames_to_languages(commit_filenames, config["file_extensions_to_languages"], config["file_extensions_to_ignore"], config["paths_to_ignore"], config["paths_to_ignore_by_repository"])

        stats = aggregate_stats(commit_languages, args.descending_years)

        if args.file_output:
            with open(args.file_output, "w") as file:
                json.dump(stats, file, indent=4, default=pydantic_encoder)
        else:
            print(json.dumps(stats, indent=4, default=pydantic_encoder))
    else:
        print("Failed to load config")