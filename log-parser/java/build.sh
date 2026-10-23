#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p target/classes
find src/main/java -name '*.java' -print0 | xargs -0 javac --release 17 -encoding UTF-8 -d target/classes
if [ "${1:-}" = "--test" ]; then
  mkdir -p target/test-classes
  find src/test/java -name '*.java' -print0 | xargs -0 javac --release 17 -encoding UTF-8 -cp target/classes -d target/test-classes
  java -Dfile.encoding=UTF-8 -cp target/classes:target/test-classes com.interview.logparser.EnvironmentTest
fi
