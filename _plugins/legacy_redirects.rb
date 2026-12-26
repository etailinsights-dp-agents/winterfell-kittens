# frozen_string_literal: true

# Makes the build answer on every address in _data/legacy_urls.yml.
#
#   redirect   A stub page at the old address that forwards to the kept page.
#   keep       Must be a real page with that exact permalink. On the preview
#              build a labeled placeholder stands in until the page is built,
#              so every address can be tested on the host from day one.
#
# The list is checked first. A malformed entry, a duplicate, a redirect to an
# address that is not kept, or a real page sitting on a retired address stops
# the build. The preview build also gets a map of all addresses at /preview-map and
# a page that shows the shared parts of the design at /preview-parts.
module Winterfell
  module LegacyUrls
    Entry = Struct.new(:path, :action, :name, :chunk, :to, :was, :folder_style, keyword_init: true) do
      def keep?
        action == "keep"
      end

      def redirect?
        action == "redirect"
      end

      # The address the built page answers on.
      def url
        folder_style ? "#{path}/" : path
      end

      # The form of the address this entry must not be built at.
      def other_form
        return nil if path == "/"

        folder_style ? path : "#{path}/"
      end
    end

    PATH      = %r!\A/(?:[a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*)?\z!.freeze
    KEEP_KEYS = %w(path action name chunk folder_style).freeze
    MOVE_KEYS = %w(path action to was).freeze
    CHUNKS    = (1..8).freeze

    module_function

    # Returns [entries, problems]. Entries are only usable when problems is empty.
    def parse(data)
      return [[], ["_data/legacy_urls.yml must be a list of addresses."]] unless data.is_a?(Array) && !data.empty?

      problems = []
      entries  = []
      data.each_with_index do |raw, index|
        label = "Entry #{index + 1}"
        unless raw.is_a?(Hash)
          problems << "#{label} is not a set of fields."
          next
        end
        path = raw["path"]
        unless path.is_a?(String) && path.match?(PATH)
          problems << "#{label}: path #{path.inspect} must look like /name or /name/name: lower case, no trailing slash, no .html."
          next
        end
        label = path
        case raw["action"]
        when "keep"
          extra = raw.keys - KEEP_KEYS
          problems << "#{label}: unknown field(s) #{extra.join(", ")} on a kept address." unless extra.empty?
          problems << "#{label}: name is missing." unless raw["name"].is_a?(String) && !raw["name"].strip.empty?
          problems << "#{label}: chunk must be a number from #{CHUNKS.first} to #{CHUNKS.last}." unless raw["chunk"].is_a?(Integer) && CHUNKS.cover?(raw["chunk"])
          problems << "#{label}: folder_style must be true or left out." unless [nil, true, false].include?(raw["folder_style"])
          problems << "#{label}: the home page cannot be folder_style." if path == "/" && raw["folder_style"]
        when "redirect"
          extra = raw.keys - MOVE_KEYS
          problems << "#{label}: unknown field(s) #{extra.join(", ")} on a retired address." unless extra.empty?
          problems << "#{label}: to is missing." unless raw["to"].is_a?(String)
          problems << "#{label}: was is missing." unless raw["was"].is_a?(String) && !raw["was"].strip.empty?
        else
          problems << "#{label}: action must be keep or redirect. It is #{raw["action"].inspect}."
        end
        entries << Entry.new(
          path: path, action: raw["action"], name: raw["name"], chunk: raw["chunk"],
          to: raw["to"], was: raw["was"], folder_style: raw["folder_style"] == true
        )
      end

      entries.group_by(&:path).each do |path, same|
        problems << "#{path} is listed #{same.size} times." if same.size > 1
      end
      kept = entries.select(&:keep?).map(&:path)
      entries.select(&:redirect?).each do |entry|
        next unless entry.to.is_a?(String)
        next if kept.include?(entry.to)

        problems << "#{entry.path}: redirects to #{entry.to}, which is not a kept address in the list."
      end
      [entries, problems]
    end

    # Every address already taken by a page, post or file from the source tree.
    def urls_in_use(site)
      in_use = {}
      site.pages.each { |page| in_use[page.url] = page }
      site.documents.each { |doc| in_use[doc.url] = doc }
      site.static_files.each { |file| in_use[file.url] ||= file }
      in_use
    end
  end

  class LegacyUrlsGenerator < Jekyll::Generator
    safe true
    priority :lowest

    def generate(site)
      entries, problems = LegacyUrls.parse(site.data["legacy_urls"])
      Winterfell.stop_build("Legacy addresses", problems) unless problems.empty?

      staging = site.config["staging"] == true
      Winterfell.require_layouts(site, "Legacy addresses", "redirect")
      Winterfell.require_layouts(site, "Legacy addresses", "placeholder", "preview-map", "preview-parts") if staging

      in_use   = LegacyUrls.urls_in_use(site)
      problems = []
      entries.each do |entry|
        if entry.redirect?
          [entry.path, "#{entry.path}/", "#{entry.path}.html"].each do |form|
            next unless in_use.key?(form)

            problems << "#{entry.path} is retired, but #{describe(in_use[form])} answers at #{form}. Remove one of them."
          end
        elsif entry.other_form && in_use.key?(entry.other_form)
          problems << "#{entry.path}: #{describe(in_use[entry.other_form])} answers at #{entry.other_form}, but the list expects #{entry.url}. Fix the permalink, or set folder_style in the list."
        end
      end
      Winterfell.stop_build("Legacy addresses", problems) unless problems.empty?

      status = entries.map do |entry|
        row = { "path" => entry.path, "action" => entry.action }
        if entry.redirect?
          target = entries.find { |other| other.path == entry.to }
          site.pages << stub(site, entry, target)
          row.merge!("to" => target.url, "was" => entry.was)
        else
          page  = in_use[entry.url]
          built = !page.nil? && !page.data["placeholder"]
          site.pages << placeholder(site, entry) if page.nil? && staging
          row.merge!("url" => entry.url, "name" => entry.name, "chunk" => entry.chunk, "built" => built)
        end
        row
      end
      site.data["legacy_status"] = status
      # For the page_url filter: each kept address and the form its page answers on.
      site.data["kept_urls"] = status.select { |row| row["action"] == "keep" }.to_h { |row| [row["path"], row["url"]] }
      if staging
        site.pages << preview_page(site, "/preview-map", "preview-map", "Preview map")
        site.pages << preview_page(site, "/preview-parts", "preview-parts", "The shared parts")
      end

      kept  = status.select { |row| row["action"] == "keep" }
      built = kept.count { |row| row["built"] }
      Jekyll.logger.info "Legacy addresses:", "#{kept.size} kept (#{built} built), #{status.size - kept.size} redirect stubs."
    end

    private

    def describe(item)
      item.respond_to?(:relative_path) ? item.relative_path.to_s : item.class.name
    end

    # Forwards to the address the kept page really answers on, so a folder-style
    # target is reached in one step.
    def stub(site, entry, target)
      page = Winterfell.page_at(site, entry.path)
      page.data.merge!(
        "layout"      => "redirect",
        "title"       => "This page has moved",
        "redirect_to" => target.url,
        "sitemap"     => false
      )
      page
    end

    def placeholder(site, entry)
      page = Winterfell.page_at(site, entry.url)
      page.data.merge!(
        "layout"      => "placeholder",
        "title"       => entry.name,
        "chunk"       => entry.chunk,
        "placeholder" => true,
        "sitemap"     => false
      )
      page
    end

    # A page that exists on the preview only. Each one knows the commit it was built
    # from: after a deploy, the live check waits until the published map names the
    # commit it expects.
    def preview_page(site, url, layout, title)
      page = Winterfell.page_at(site, url)
      page.data.merge!(
        "layout"       => layout,
        "title"        => title,
        "preview_only" => true,
        "commit"       => ENV["GITHUB_SHA"],
        "sitemap"      => false
      )
      page
    end
  end
end
