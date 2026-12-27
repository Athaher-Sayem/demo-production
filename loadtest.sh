#!/bin/sh
# Measure how many requests the server answers with different gunicorn settings.
# Needs wrk, and the DJANGO_ and POSTGRES_ variables from README.md.
set -e
SECONDS_EACH=${SECONDS_EACH:-10}
VISITORS=${VISITORS:-50}
IMAGE=$(ls staticfiles/home/loadtest/img_000001.*.jpg | head -1)

echo "| Setting | Page | Requests per second | Half answered within | 99% answered within | Errors |"
echo "|---|---|---|---|---|---|"
for setting in "--workers 1" "--workers 3" "--workers 9" "--workers 3 --threads 4"; do
  # shellcheck disable=SC2086
  gunicorn demo_project.wsgi:application --bind 127.0.0.1:8000 $setting --log-level warning &
  server=$!
  trap 'kill $server 2>/dev/null' EXIT
  for _ in $(seq 40); do curl -sfo /dev/null http://127.0.0.1:8000/ && break; sleep 0.5; done
  for target in "Home page|/" "1 MB image|/static/${IMAGE#staticfiles/}"; do
    wrk -t2 -c5 -d2s "http://127.0.0.1:8000${target#*|}" > /dev/null # warm up
    result=$(wrk -t2 -c"$VISITORS" -d"${SECONDS_EACH}s" --latency "http://127.0.0.1:8000${target#*|}")
    echo "$result" >&2
    echo "$result" | awk -v setting="$setting" -v name="${target%|*}" '
      /^ +50%/ { half = $2 } /^ +99%/ { most = $2 } /Requests\/sec/ { rate = $2 }
      /Socket errors/ { gsub(",", ""); errors += $4 + $6 + $8 + $10 } /Non-2xx/ { errors += $NF }
      END { printf "| `%s` | %s | %.0f | %s | %s | %d |\n", setting, name, rate, half, most, errors }'
  done
  kill $server; wait $server 2>/dev/null || true
done
