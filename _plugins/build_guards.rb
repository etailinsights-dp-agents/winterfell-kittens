# frozen_string_literal: true

# Two guards that the build itself enforces, so they cannot be skipped.
#
# 1. Settings that contradict each other stop every build before it starts.
#      Preview build      staging is true and url is not the live address.
#      Production build   staging is absent, url is the live address, baseurl is empty.
#    A preview can therefore never be published at the live address, and a
#    production build can never carry the preview's noindex.
#
# 2. Launch blockers stop a production build:
#      a fact in _config.yml still listed under confirm,
#      a kept address from _data/legacy_urls.yml with no finished page.
#    A preview build lists the same blockers on its preview map and carries on.
module Winterfell
  module BuildGuards
    module_function

    def setting_problems(config)
      problems = []
      live     = config["production_url"].to_s
      url      = config["url"].to_s
      baseurl  = config["baseurl"].to_s
      staging  = config["staging"]

      unless live.match?(%r!\Ahttps://[a-z0-9.-]+\z!)
        problems << "production_url must be the live address, such as https://www.example.com, with no path or trailing slash. It is #{live.inspect}."
      end
      unless [nil, true, false].include?(staging)
        problems << "staging must be true or left out. It is #{staging.inspect}."
      end
      unless baseurl.empty? || baseurl.match?(%r!\A/[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*\z!)
        problems << "baseurl must be empty or start with a slash and not end with one. It is #{baseurl.inspect}."
      end

      if staging == true
        if url == live
          problems << "staging is on but url is the live address. A preview build must use its own url (see _config.staging.yml)."
        end
      else
        if url != live
          problems << "url is #{url.inspect} but staging is off. Only a preview build may use another address than production_url."
        end
        unless baseurl.empty?
          problems << "baseurl is #{baseurl.inspect} but staging is off. A production build is served from the root."
        end
      end
      problems
    end

    def launch_blockers(site)
      blockers = []
      (site.config["confirm"] || {}).each do |key, reason|
        blockers << "Unconfirmed in _config.yml: #{key}. #{reason}"
      end

      status = site.data["legacy_status"]
      if status.nil?
        blockers << "The legacy address list was not processed (_plugins/legacy_redirects.rb did not run)."
      else
        status.each do |row|
          next unless row["action"] == "keep" && !row["built"]

          blockers << "Not built yet: #{row["path"]} (#{row["name"]}, chunk #{row["chunk"]})"
        end
      end
      blockers
    end
  end
end

Jekyll::Hooks.register :site, :after_init do |site|
  problems = Winterfell::BuildGuards.setting_problems(site.config)
  Winterfell.stop_build("Settings", problems) unless problems.empty?
end

Jekyll::Hooks.register :site, :pre_render do |site|
  blockers = Winterfell::BuildGuards.launch_blockers(site)
  site.data["launch_blockers"] = blockers
  next if blockers.empty?

  if site.config["staging"] == true
    Jekyll.logger.info "Launch blockers:", "#{blockers.size} open. They are listed on the preview map."
  else
    Winterfell.stop_build("Launch blocker", blockers)
  end
end
