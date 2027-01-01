#!/usr/bin/env bash

#MISE description="Regenerate the pictures of the apps for the stores, in assets, from a fresh demo instance"
#USAGE flag "--only <only>" help="Only take these shots: names or name prefixes, comma separated (see --list)"
#USAGE flag "--list" help="List the shots and exit"
#USAGE flag "--keep" help="Leave the instance running afterwards, to look at the demo data by hand"
#USAGE flag "--reuse" help="Reuse the running instance and its data from the last run, instead of a fresh one (only for fixing a shot)"
#USAGE flag "--no-install" help="Leave the pictures in .build-cache/store-screenshots/out instead of copying them into assets"
#USAGE flag "--headed" help="Show the browser while taking the pictures"
#USAGE flag "--log <log>" default="info" help="Log output" {
#USAGE   choices "info" "debug" "trace"
#USAGE }

set -e -o pipefail

# The same as the pictures of the docs, with the shots and the screens of the stores. The flags
# above reach it as the variables they are in.
export usage_instance=store-screenshots
export usage_config=src/docs/screenshots/store.toml
exec ./tasks/build/docs-screenshots.sh
