include .env

$(eval export $(shell sed -ne 's/ *#.*$$//; /./ s/=.*$$// p' .env))

run:
	cd src && python github_stats.py -u twarsop -s 2020-01-01 -t 2026-12-31 -f github_stats.json -d