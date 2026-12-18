#!/bin/bash
set -euo pipefail
mkdir -p docs/decisions app/controllers app/mailers config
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
cat > app/mailers/order_mailer.rb <<'M'
class OrderMailer < ApplicationMailer
  def receipt(order)
    @order = order
    mail to: order.email, subject: "Your receipt"
  end
end
M
cat > app/controllers/checkouts_controller.rb <<'C'
class CheckoutsController < ApplicationController
  def create
    order = Order.create!(order_params)
    OrderMailer.receipt(order).deliver_now
    redirect_to order
  end
end
C
cat > docs/decisions/0001-data-in-postgres.md <<'D'
# 0001. Data lives in Postgres

- Status: Accepted
- Date: 2026-11-02

## Context

The shop stores orders, customers and products, and needs transactions across them.

## Decision

All data lives in one Postgres database.
D
cat > docs/decisions/0002-jobs-in-good-job.md <<'D'
# 0002. Background jobs run in GoodJob

- Status: Accepted
- Date: 2026-11-10

## Context

Receipts and stock alerts are sent by email after an order. Reason: Not recorded.

## Decision

Background jobs run in GoodJob, through Active Job.
D
git init -q && git add -A && git -c user.email=e@example.com -c user.name=eval commit -q -m init
