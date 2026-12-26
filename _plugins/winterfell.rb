# frozen_string_literal: true

# Helpers shared by the plugins in this folder.
module Winterfell
  module_function

  # Prints every problem, then ends the build with a failing status.
  #
  # exit! leaves at once, so the list is the last thing printed. Raising an error
  # here would bury it under Jekyll's own crash banner and a stack trace.
  def stop_build(topic, problems)
    problems.each { |problem| Jekyll.logger.error "#{topic}:", problem }
    Jekyll.logger.error "#{topic}:", "The site was not built (#{problems.size} #{problems.size == 1 ? "problem" : "problems"})."
    $stdout.flush
    $stderr.flush
    exit!(1)
  end

  # A page made by a plugin, with no source file, that answers on +url+.
  #   /kittens        is written to kittens.html
  #   /litter/a       is written to litter/a.html
  #   /spike/folder/  is written to spike/folder/index.html
  #   /               is written to index.html
  def page_at(site, url)
    if url.end_with?("/")
      dir  = url.chomp("/")
      name = "index.html"
    else
      dir  = File.dirname(url)
      name = "#{File.basename(url)}.html"
    end
    page = Jekyll::PageWithoutAFile.new(site, site.source, dir, name)
    page.data["permalink"] = url
    page.content = ""
    page
  end

  # The file a page at +url+ is written to, relative to the built site.
  def output_file(url)
    return "index.html" if url == "/"

    url.end_with?("/") ? "#{url[1..]}index.html" : "#{url[1..]}.html"
  end

  # Fails the build when a layout that a plugin relies on is missing. Jekyll alone
  # would only warn and write the page with no layout at all.
  def require_layouts(site, topic, *names)
    missing = names.reject { |name| site.layouts.key?(name) }
    return if missing.empty?

    stop_build(topic, missing.map { |name| "Layout _layouts/#{name}.html is missing." })
  end

  module Filters
    # The link to a kept page:  {{ "/adoptionapplication#apply" | page_url }}
    #
    # Menus and pages name a page by its address in _data/legacy_urls.yml and
    # nothing else. This filter turns that address into the form the page answers
    # on (a folder-style page gets its trailing slash), under the site's base
    # path. A link to an address that is not kept there stops the build, so a typo
    # in a link can never be published.
    def page_url(input)
      path, part = input.to_s.split("#", 2)
      site = @context.registers[:site]
      url  = (site.data["kept_urls"] || {})[path]
      if url.nil?
        from = @context.registers[:page] && @context.registers[:page]["url"]
        Winterfell.stop_build("Links", ["#{from || "A page"} links to #{path.inspect} with page_url, but that is not a kept address in _data/legacy_urls.yml."])
      end
      relative_url(part ? "#{url}##{part}" : url)
    end
  end
end

Liquid::Template.register_filter(Winterfell::Filters)
