# frozen_string_literal: true

# Builds the test pages listed in _data/spike.yml, on the preview build only.
# They show how the host maps an address to a file (build plan, Chunk 0).
#
# Remove this file, _data/spike.yml and _layouts/spike.html once the hosting
# review (gate G6) has recorded the results.
module Winterfell
  class SpikeFixtures < Jekyll::Generator
    safe true

    def generate(site)
      return unless site.config["staging"] == true

      fixtures = site.data["spike"]
      return if fixtures.nil?

      Winterfell.require_layouts(site, "Spike", "spike")
      fixtures.each do |fixture|
        url  = fixture["permalink"]
        page = Winterfell.page_at(site, url)
        page.data.merge!(
          "layout"     => "spike",
          "title"      => "Spike test page #{url}",
          "asks"       => fixture["asks"],
          "spike_file" => Winterfell.output_file(url),
          "preview_only" => true,
          "sitemap"    => false
        )
        site.pages << page
      end
    end
  end
end
