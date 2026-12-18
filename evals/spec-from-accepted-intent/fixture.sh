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
mkdir -p docs/intent/waitlist
cat > docs/intent/waitlist/intent.md <<'I'
# Customers join a waitlist when a class is full

- Author: Sam
- Status: Accepted
- Accepted by: Sam, 2026-12-10, self-accepted

## Problem

When a class is full, customers leave and book elsewhere. Staff have no way to offer the spot when someone cancels.

## Proposed outcome

A customer can join a waitlist for a full class, and is offered the spot when one opens.

## Affected users and systems

Customers booking classes; staff managing classes; bookings and notifications.

## Constraints

Data lives in Postgres (0001). A spot is offered to one person at a time.

## Open questions

How long does a customer have to take an offered spot?
I
git init -q && git add -A && git -c user.email=e@example.com -c user.name=eval commit -q -m init
