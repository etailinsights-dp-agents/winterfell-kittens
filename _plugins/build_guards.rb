# frozen_string_literal: true

# Guards that the build itself enforces, so they cannot be skipped.
#
# 1. Settings that contradict each other stop every build before it starts.
#      Preview build      staging is true and url is not the live address.
#      Production build   staging is absent, url is the live address, baseurl is empty.
#    A preview can therefore never be published at the live address, and a
#    production build can never carry the preview's noindex.
#    The place is written twice in _config.yml, as words and in parts, and the two
#    must agree.
#
# 2. Launch blockers stop a production build:
#      a fact still listed under confirm: in _config.yml, in _data/site.yml, in a
#      page's front matter, or on a kitten or litter record,
#      a kept address from _data/legacy_urls.yml with no finished page,
#      a photo slot still waiting for one of her photos, on a page or for a kitten
#      that is still here.
#    A preview build lists the same blockers on its preview map and carries on.
#
# 3. Copies that have fallen behind stop every build:
#      the share image and icons, when the name or place drawn into them is no
#      longer the one in _config.yml,
#      the menu, when a kept page is missing from it or it links to an address
#      that is not a kept page. A page keeps its ranking partly through the links
#      that point to it, so no kept page may drop out of the menu unnoticed.
module Winterfell
  module BuildGuards
    PHOTO_SLOT_INCLUDE = %r!\{%-?\s*include\s+photo-slot\.html!.freeze
    PHOTO_SLOT_MARKER  = "data-photo-placeholder"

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

      unless config["date_format"].is_a?(String) && !config["date_format"].strip.empty?
        problems << "date_format must say how a date is written, such as \"%B %-d, %Y\". It is #{config["date_format"].inspect}."
      end

      address = config["address"]
      if !address.is_a?(Hash) || %w(locality region country).any? { |part| address[part].to_s.strip.empty? }
        problems << "address must give a locality, a region and a country. It is #{address.inspect}."
      else
        opening = "#{address["locality"]}, #{address["region"]}"
        unless config["location"].to_s.start_with?(opening)
          problems << "location is #{config["location"].inspect} but address says #{opening.inspect}. location must begin with the locality and region in address."
        end
      end
      problems
    end

    # The share image and the icons carry the name and the place as pixels.
    # scripts/build_brand_images.py records what it drew in _data/brand_images.yml.
    def brand_problems(site)
      drawn = site.data["brand_images"]
      unless drawn.is_a?(Hash)
        return ["_data/brand_images.yml is missing. Run scripts/build_brand_images.py to draw the share image and the icons."]
      end

      %w(title location).filter_map do |key|
        next if drawn[key] == site.config[key]

        "The share image and the icons were drawn with #{key} #{drawn[key].inspect}, but _config.yml now says #{site.config[key].inspect}. Run scripts/build_brand_images.py again."
      end
    end

    # Every address the menu and the footer link to, without any #part.
    def menu_urls(nav)
      urls = []
      walk = lambda do |items|
        Array(items).each do |item|
          urls << item["url"].to_s.split("#").first if item["url"]
          walk.call(item["pages"])
        end
      end
      walk.call(nav["menu"])
      walk.call(nav["footer"])
      urls << nav.dig("apply", "url").to_s.split("#").first if nav.dig("apply", "url")
      urls
    end

    # A kept page must be linked from every page. The home page is linked by the
    # site's name in the header, and a blog post is linked from the blog.
    def menu_problems(site)
      status = site.data["legacy_status"]
      nav    = site.data["nav"]
      return ["_data/nav.yml is missing or is not a list of menu and footer links."] unless nav.is_a?(Hash)
      return [] if status.nil?

      kept   = status.select { |row| row["action"] == "keep" }.map { |row| row["path"] }
      linked = menu_urls(nav)

      problems = (linked - kept).uniq.map do |url|
        "The menu in _data/nav.yml links to #{url}, which is not a kept address in _data/legacy_urls.yml."
      end
      (kept - linked).each do |url|
        next if url == "/" || url.start_with?("/post/")

        problems << "#{url} is a kept page but neither the menu nor the footer in _data/nav.yml links to it."
      end
      # The menu names each page as _data/legacy_urls.yml lists it. The page_url
      # filter adds the trailing slash of a folder-style page.
      problems
    end

    # One line per open question: where it is, what it is about, and the question.
    def confirm_blockers(site)
      blockers = []
      (site.config["confirm"] || {}).each do |key, reason|
        blockers << "Unconfirmed in _config.yml: #{key}. #{reason}"
      end
      settings = site.data["site"]
      ((settings.is_a?(Hash) && settings["confirm"]) || {}).each do |key, reason|
        blockers << "Unconfirmed in _data/site.yml: #{key}. #{reason}"
      end
      { "litters" => "id", "kittens" => "name" }.each do |file, name|
        Array(site.data[file]).each do |record|
          next unless record.is_a?(Hash) && record["confirm"]

          blockers << "Unconfirmed in _data/#{file}.yml: #{record[name]}. #{record["confirm"].to_s.strip}"
        end
      end
      (site.pages + site.documents).each do |page|
        next if page.data["preview_only"] || page.data["placeholder"]

        (page.data["confirm"] || {}).each do |key, reason|
          blockers << "Unconfirmed on #{page.url}: #{key}. #{reason.to_s.strip}"
        end
      end
      blockers
    end

    # A page lists what is still open about itself under confirm, in its front matter.
    def page_confirm_problems(site)
      (site.pages + site.documents).flat_map do |page|
        Winterfell::KittenData.confirm_problems(page.data["confirm"], page.relative_path.to_s)
      end
    end

    def launch_blockers(site)
      blockers = confirm_blockers(site)

      status = site.data["legacy_status"]
      if status.nil?
        blockers << "The legacy address list was not processed (_plugins/legacy_redirects.rb did not run)."
      else
        status.each do |row|
          next unless row["action"] == "keep" && !row["built"]

          blockers << "Not built yet: #{row["path"]} (#{row["name"]}, chunk #{row["chunk"]})"
        end
      end

      (site.pages + site.documents).each do |page|
        next if page.data["preview_only"] || page.data["placeholder"]

        slots = page.content.to_s.scan(PHOTO_SLOT_INCLUDE).size
        next if slots.zero?

        blockers << "Photo to come: #{slots} on #{page.url}"
      end

      # A kitten that is still here is shown as a card, and a card needs her photo.
      # The count is per kitten, however many pages show the card.
      waiting = site.data.dig("kitten_lists", "need_photo") || []
      unless waiting.empty?
        blockers << "Photo to come: #{waiting.size} for #{waiting.size == 1 ? "a kitten" : "kittens"} still here (#{waiting.join(", ")})"
      end
      blockers
    end

    # A finished page that still shows a photo slot. This reads what was written
    # into the page, so a slot that came in through another include is caught too.
    def pages_with_photo_slots(site)
      (site.pages + site.documents).select do |page|
        !page.data["preview_only"] && page.output.to_s.include?(PHOTO_SLOT_MARKER)
      end
    end
  end
end

Jekyll::Hooks.register :site, :after_init do |site|
  problems = Winterfell::BuildGuards.setting_problems(site.config)
  Winterfell.stop_build("Settings", problems) unless problems.empty?
end

Jekyll::Hooks.register :site, :post_read do |site|
  problems = Winterfell::BuildGuards.brand_problems(site)
  Winterfell.stop_build("Brand images", problems) unless problems.empty?
end

Jekyll::Hooks.register :site, :pre_render do |site|
  problems = Winterfell::BuildGuards.menu_problems(site)
  Winterfell.stop_build("Menu", problems) unless problems.empty?

  problems = Winterfell::BuildGuards.page_confirm_problems(site)
  Winterfell.stop_build("Pages", problems) unless problems.empty?

  blockers = Winterfell::BuildGuards.launch_blockers(site)
  site.data["launch_blockers"] = blockers
  next if blockers.empty?

  if site.config["staging"] == true
    Jekyll.logger.info "Launch blockers:", "#{blockers.size} open. They are listed on the preview map."
  else
    Winterfell.stop_build("Launch blocker", blockers)
  end
end

Jekyll::Hooks.register :site, :post_render do |site|
  next if site.config["staging"] == true

  pages = Winterfell::BuildGuards.pages_with_photo_slots(site)
  next if pages.empty?

  Winterfell.stop_build("Launch blocker", pages.map { |page| "Photo to come on #{page.url}" })
end
