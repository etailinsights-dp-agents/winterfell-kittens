# frozen_string_literal: true

source "https://rubygems.org"

ruby file: ".ruby-version"

# Versions are pinned so that every build uses the same generator.
# Gemfile.lock records the exact version of everything they depend on.
gem "jekyll", "4.4.1"

# Liquid 4, which Jekyll renders templates with, loads bigdecimal without declaring it.
# Ruby stops shipping bigdecimal as a default gem from 3.4 on, so it is named here.
gem "bigdecimal", "~> 4.1"
