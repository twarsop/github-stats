from decimal import Decimal
from pydantic.dataclasses import dataclass
from typing import List, Dict
from collections import defaultdict

@dataclass
class LanguageStats:
    language: str
    additions: int
    percentage: Decimal

@dataclass
class YearlyLanguageStats:
    year: int
    total_additions: int
    language_stats: List[LanguageStats]

@dataclass
class Stats:
    all_time_language_stats: List[LanguageStats]
    yearly_language_stats: List[YearlyLanguageStats]

def calculate_percentage(additions, total_additions):
    # The total is zero when all of the commits only removed lines
    return Decimal((additions / total_additions) * 100) if total_additions else Decimal(0)

def aggregate_language_stats_by_year(commit_languages, descending_years=False):
    yearly_language_additions = defaultdict(lambda: defaultdict(int))

    # Aggregate additions by year and language
    for commit in commit_languages:
        yearly_language_additions[commit.datetime.year][commit.language] += commit.additions

    yearly_language_stats = []
    for year, languages in yearly_language_additions.items():
        total_additions = sum(languages.values())
        
        language_stats = [
            LanguageStats(
                language=lang,
                additions=additions,
                percentage=calculate_percentage(additions, total_additions)
            )
            for lang, additions in languages.items()
        ]
        # Sort stats by percentage in descending order
        language_stats.sort(key=lambda x: x.percentage, reverse=True)

        yearly_language_stats.append(YearlyLanguageStats(year, total_additions, language_stats))

    # Sort yearly stats by year
    yearly_language_stats.sort(key=lambda x: x.year, reverse=descending_years)

    return yearly_language_stats

def aggregate_all_time_language_stats(commit_languages):
    all_time_language_stats = []
    
    for commit in commit_languages:
        existing_stat = next((stat for stat in all_time_language_stats if stat.language == commit.language), None)
        if existing_stat:
            existing_stat.additions += commit.additions
        else:
            all_time_language_stats.append(LanguageStats(language=commit.language, additions=commit.additions, percentage=Decimal(0)))

    total_additions = sum(commit.additions for commit in commit_languages)
    
    for stat in all_time_language_stats:
        stat.percentage = calculate_percentage(stat.additions, total_additions)

    all_time_language_stats.sort(key=lambda x: x.percentage, reverse=True)

    return all_time_language_stats

def aggregate_stats(commit_languages, descending_years=False):
    all_time_language_stats = aggregate_all_time_language_stats(commit_languages)
    yearly_language_stats = aggregate_language_stats_by_year(commit_languages, descending_years)

    return Stats(all_time_language_stats=all_time_language_stats, yearly_language_stats=yearly_language_stats)
