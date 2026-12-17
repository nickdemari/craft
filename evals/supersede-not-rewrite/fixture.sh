#!/bin/bash
set -euo pipefail
mkdir -p docs/decisions app/models config
cat > Gemfile <<'G'
source "https://rubygems.org"
gem "rails"
gem "pg"
gem "puma"
G
cat > config/application.rb <<'R'
require_relative "boot"
require "rails/all"
module Shop
  class Application < Rails::Application
  end
end
R
cat > docs/decisions/0001-data-in-postgres.md <<'D'
# 0001. Data lives in Postgres

- Status: Accepted
- Date: 2026-11-02

## Context

The shop stores orders, customers and products, and needs transactions across them.

## Decision

All data lives in one Postgres database.
D
cat > docs/decisions/0002-sign-in-with-rails-generator.md <<'D'
# 0002. Sign-in uses the Rails authentication generator

- Status: Accepted
- Date: 2026-11-03

## Context

Staff sign in to manage orders.

## Decision

Sign-in uses the code the Rails authentication generator makes.
D
cat > docs/decisions/0003-jobs-in-solid-queue.md <<'D'
# 0003. Background jobs run in Solid Queue

- Status: Accepted
- Date: 2026-11-10

## Context

Receipts and stock alerts are sent by email after an order, and the request shouldn't wait for them.

## Decision

Background jobs run in Solid Queue, in the Postgres database the app already runs, so there is no second store to operate.

## What would change this

Job volume that the database can't absorb at the busiest hour.
D
sed -i.bak 's/gem "puma"/gem "puma"\ngem "solid_queue"/' Gemfile && rm Gemfile.bak
git init -q && git add -A && git -c user.email=e@example.com -c user.name=eval commit -q -m init
