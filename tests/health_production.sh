# Sourced by health_delivery.sh with the extracted, signed amd64 Ubuntu packages.
res=$(realpath "$HEALTH_RUNTIME_ROOT")
mkdir "$base/ipc" "$base/app" "$base/logs"
cat >"$base/node" <<'EOF'
#!/bin/sh
lib=/res/usr/lib/x86_64-linux-gnu
exec "$lib/ld-linux-x86-64.so.2" --library-path "$lib" /res/usr/bin/node "$@"
EOF
runtime=(-v "$base/node:/usr/bin/node:ro" -v "$base/ipc:/ipc" -v "$res:/res:ro"
  -v "$res/usr/share/nodejs:/usr/share/nodejs:ro")
cat >"$base/nginx" <<'EOF'
#!/bin/sh
lib=$HEALTH_RUNTIME_ROOT/usr/lib/x86_64-linux-gnu
exec "$lib/ld-linux-x86-64.so.2" --library-path "$lib" "$HEALTH_RUNTIME_ROOT/usr/sbin/nginx" "$@"
EOF
chmod 755 "$base/node" "$base/nginx"
# Only relocate files, socket and loopback port for the disposable runtime.
sed -e "s|/opt/glass-onion|$base|g;s|/run/glass-onion|$base|g;s|/etc/nginx/mime.types|$res/etc/nginx/mime.types|" \
  -e "s|/srv/glass-onion/current|$base/app/dist|;s/:8080/:18084/g" \
  ansible/roles/portal/files/nginx.conf >"$base/nginx.conf"
sed "s|/run/abbey-health.sock|$base/ipc/report.sock|;s/:8080/:18084/g" \
  ansible/roles/health_receiver/files/abbey-health.enabled >"$base/gate"
cp tests/health_production.mjs "$base/app/"
export LAB="$base" PLAYWRIGHT_BROWSERS_PATH="$app/.playwright"
export LD_LIBRARY_PATH="$PLAYWRIGHT_BROWSERS_PATH/libs/usr/lib/x86_64-linux-gnu"
(
  cd "$app"
  git ls-files -z | tar --null -T - -cf - | tar -xf - -C "$base/app"
  cd "$base/app"
  mkdir node_modules
  for dep in "$app"/node_modules/* "$app"/node_modules/.bin; do ln -s "$dep" node_modules/; done
  HOME="$base" npm run build
  echo '{}' >dist/release.json
)
"$base/nginx" -p "$base" -e stderr -c "$base/nginx.conf" -t
"$base/nginx" -p "$base" -e stderr -c "$base/nginx.conf"
HOME="$base" node "$base/app/health_production.mjs" &
browser_pid=$!
