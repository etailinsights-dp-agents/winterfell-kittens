# frozen_string_literal: true

require "date"
require "digest"
require "json"

# Checks the kitten and litter records, and hands the pages ready-made lists.
#
# 1. Every build stops on a record that breaks a rule of the data model (SPEC.md,
#    "Data model"): a missing or unknown field, a litter that does not resolve, an
#    unknown status, a go-home date under the go-home age, a photo that is missing,
#    too heavy or not prepared. Because the build does the checking, a page can
#    never be printed from a record that was not checked.
#
# 2. No record may hold a buyer. A field the model does not know stops the build,
#    and a field whose name suggests a person is refused by name.
#
# 3. The pages do not sort or filter. They print site.data.kitten_lists, made here:
#      available, waitlist_only, reserved   kittens that are still here, by status
#      upcoming    litters that are expected, or born with no kitten listed yet
#      earlier     kittens that are home, by litter, newest first
#      gallery     what the Kitten gallery shows, by litter, newest first
#      need_photo  kittens that are still here and have no photo
#    Which kittens go into earlier and gallery follows earlier_listings in
#    _data/site.yml.
module Winterfell
  module KittenData
    PLACED        = "placed"
    LITTER_FIELDS = %w(id born expected lettered collaboration placed sire queen note confirm).freeze
    KITTEN_FIELDS = %w(name litter sex color status go_home_on photos note pedigree_url confirm).freeze
    SITE_FIELDS   = %w(selection_age_weeks go_home_age_weeks go_home_age_latest_weeks earlier_listings upcoming_litters confirm).freeze
    EARLIER       = %w(available_kittens gallery).freeze
    SEXES         = %w(male female).freeze
    HELD          = %w(awaiting_deposit reserved on_hold).freeze
    ID            = %r!\A[A-Za-z0-9][A-Za-z0-9.-]*\z!.freeze
    EXPECTED      = %r!\A\d{4}-(0[1-9]|1[0-2])\z!.freeze
    WEB_ADDRESS   = %r!\Ahttps://[^\s<>"]+\z!.freeze
    PHOTO_PATH    = %r!\A[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*\.jpe?g\z!.freeze
    # Field names that would hold a person. None is ever allowed in a record.
    BUYER_FIELD   = %r!buyer|famil|owner|adopt|customer|client|reserved_?(by|for)|sold_?to|surname|last_?name|email|phone|address|town|city|zip|contact!i.freeze
    MIN_GO_HOME   = 12
    PHOTOS        = "photos"
    PHOTO_BYTES   = 500_000
    MANIFEST      = "assets/photos/manifest.json"
    SIZES_STEP    = "Run scripts/build_photos.py."

    module_function

    def text?(value)
      value.is_a?(String) && !value.strip.empty?
    end

    def flag?(value)
      [nil, true, false].include?(value)
    end

    def unknown_fields(record, allowed, label, file)
      (record.keys.map(&:to_s) - allowed).map do |key|
        if key.match?(BUYER_FIELD)
          "#{file}: #{label} has a field named #{key}. This repo is public: no buyer's or family's name, town or contact is ever stored."
        else
          "#{file}: #{label} has an unknown field, #{key}. The fields are: #{allowed.join(", ")}."
        end
      end
    end

    def settings_problems(settings)
      file = "_data/site.yml"
      return ["#{file} is missing or is not a set of named facts."] unless settings.is_a?(Hash)

      problems = unknown_fields(settings, SITE_FIELDS, "the file", file)
      %w(selection_age_weeks go_home_age_weeks go_home_age_latest_weeks).each do |key|
        value = settings[key]
        problems << "#{file}: #{key} must be a whole number of weeks. It is #{value.inspect}." unless value.is_a?(Integer) && value.positive?
      end
      earliest, latest = settings.values_at("go_home_age_weeks", "go_home_age_latest_weeks")
      if earliest.is_a?(Integer) && earliest < MIN_GO_HOME
        problems << "#{file}: go_home_age_weeks is #{earliest}. No kitten goes home before #{MIN_GO_HOME} weeks."
      end
      if earliest.is_a?(Integer) && latest.is_a?(Integer) && latest < earliest
        problems << "#{file}: go_home_age_latest_weeks (#{latest}) is under go_home_age_weeks (#{earliest})."
      end
      unless EARLIER.include?(settings["earlier_listings"])
        problems << "#{file}: earlier_listings must be #{EARLIER.join(" or ")}. It is #{settings["earlier_listings"].inspect}."
      end
      unless settings["upcoming_litters"].nil? || settings["upcoming_litters"].is_a?(String)
        problems << "#{file}: upcoming_litters must be text."
      end
      problems + confirm_problems(settings["confirm"], file)
    end

    # A confirm list names each open question and says what it is.
    def confirm_problems(confirm, where)
      return [] if confirm.nil?
      return ["#{where}: confirm must be a list of names, each with its question."] unless confirm.is_a?(Hash)

      confirm.reject { |_, question| text?(question) }.map { |key, _| "#{where}: confirm lists #{key} without saying what is to be confirmed." }
    end

    def litter_problems(litters, cats, today)
      file = "_data/litters.yml"
      return ["#{file} is missing or is not a list of litters."] unless litters.is_a?(Array)

      problems = []
      seen = {}
      litters.each_with_index do |litter, index|
        label = "litter #{index + 1}"
        unless litter.is_a?(Hash)
          problems << "#{file}: #{label} is not a set of fields."
          next
        end
        id = litter["id"]
        if id.is_a?(String) && id.match?(ID)
          label = "litter #{id}"
          problems << "#{file}: #{label} is listed twice." if seen[id]
          seen[id] = true
        else
          problems << "#{file}: #{label} needs an id made of letters, digits, dots and dashes, such as O.2. It is #{id.inspect}."
        end
        problems.concat(unknown_fields(litter, LITTER_FIELDS, label, file))

        born, expected = litter["born"], litter["expected"]
        if born.nil? == expected.nil?
          problems << "#{file}: #{label} needs born or expected, and not both."
        elsif born && !born.is_a?(Date)
          problems << "#{file}: #{label}: born must be a date written as YEAR-MONTH-DAY. It is #{born.inspect}."
        elsif born && born > today
          problems << "#{file}: #{label}: born is #{born}, which is in the future. A litter that is not born yet uses expected."
        elsif expected && !expected.to_s.match?(EXPECTED)
          problems << "#{file}: #{label}: expected must be a month written as \"YEAR-MONTH\", such as \"2027-03\". It is #{expected.inspect}."
        end
        %w(lettered collaboration placed).each do |key|
          problems << "#{file}: #{label}: #{key} must be true or false. It is #{litter[key].inspect}." unless flag?(litter[key])
        end
        problems << "#{file}: #{label} is marked placed, but it is not born yet." if litter["placed"] == true && born.nil?
        %w(sire queen).each do |key|
          name = litter[key]
          next if name.nil?

          if cats.nil?
            problems << "#{file}: #{label} names its #{key}, but there are no cat records yet (_data/cats.yml)."
          elsif !cats.include?(name)
            problems << "#{file}: #{label}: the #{key} #{name.inspect} is not a cat in _data/cats.yml."
          end
        end
        %w(note confirm).each do |key|
          problems << "#{file}: #{label}: #{key} must be text." unless litter[key].nil? || text?(litter[key])
        end
      end
      problems
    end

    def kitten_problems(kittens, litters, statuses, go_home_weeks, photos)
      file = "_data/kittens.yml"
      return ["#{file} is missing or is not a list of kittens."] unless kittens.is_a?(Array)

      by_id    = litters.select { |litter| litter.is_a?(Hash) }.to_h { |litter| [litter["id"], litter] }
      known    = statuses.keys + [PLACED]
      problems = []
      seen     = {}
      kittens.each_with_index do |kitten, index|
        label = "kitten #{index + 1}"
        unless kitten.is_a?(Hash)
          problems << "#{file}: #{label} is not a set of fields."
          next
        end
        if text?(kitten["name"])
          label = kitten["name"]
        else
          problems << "#{file}: #{label} has no name."
        end

        # Two litters can each have a kitten of one name, so a kitten is named with its litter.
        litter = by_id[kitten["litter"]]
        if litter.nil?
          problems << "#{file}: #{label}: the litter #{kitten["litter"].inspect} is not in _data/litters.yml."
        else
          label = "#{label} (#{litter["id"]})" if text?(kitten["name"])
        end
        problems.concat(unknown_fields(kitten, KITTEN_FIELDS, label, file))
        if litter
          key = [litter["id"], kitten["name"]]
          problems << "#{file}: #{label} is listed twice." if seen[key]
          seen[key] = true
          problems << "#{file}: #{label}: litter #{litter["id"]} is marked placed with no kitten listed by name, so it cannot have this record." if litter["placed"] == true
          problems << "#{file}: #{label}: litter #{litter["id"]} is not born yet, so it cannot have kittens." unless litter["born"].is_a?(Date)
        end
        problems << "#{file}: #{label}: sex must be male or female. It is #{kitten["sex"].inspect}." unless SEXES.include?(kitten["sex"])
        problems << "#{file}: #{label} has no color." unless text?(kitten["color"])
        unless known.include?(kitten["status"])
          problems << "#{file}: #{label}: the status #{kitten["status"].inspect} is unknown. Use one of: #{known.join(", ")}."
        end

        go_home = kitten["go_home_on"]
        if go_home && !go_home.is_a?(Date)
          problems << "#{file}: #{label}: go_home_on must be a date written as YEAR-MONTH-DAY. It is #{go_home.inspect}."
        elsif go_home && litter && litter["born"].is_a?(Date) && go_home < litter["born"] + (7 * go_home_weeks)
          problems << "#{file}: #{label}: go_home_on is #{go_home}, under #{go_home_weeks} weeks after the birth on #{litter["born"]}. The earliest is #{litter["born"] + (7 * go_home_weeks)}."
        end
        problems.concat(photo_problems(kitten["photos"], label, file, photos))
        %w(note confirm).each do |key|
          problems << "#{file}: #{label}: #{key} must be text." unless kitten[key].nil? || text?(kitten[key])
        end
        link = kitten["pedigree_url"]
        problems << "#{file}: #{label}: pedigree_url must be a full https address. It is #{link.inspect}." unless link.nil? || link.to_s.match?(WEB_ADDRESS)
      end
      problems
    end

    # +photos+ is { "root" => the site's source folder, "manifest" => what the image step wrote }.
    def photo_problems(listed, label, file, photos)
      return [] if listed.nil?
      return ["#{file}: #{label}: photos must be a list of files in #{PHOTOS}/."] unless listed.is_a?(Array)

      listed.flat_map do |name|
        unless name.is_a?(String) && name.match?(PHOTO_PATH)
          next ["#{file}: #{label}: the photo #{name.inspect} must be a .jpg in #{PHOTOS}/, named in lower case letters, digits and dashes, such as kittens/orion-1.jpg."]
        end
        path = File.join(photos["root"], PHOTOS, name)
        next ["#{file}: #{label}: the photo #{PHOTOS}/#{name} does not exist."] unless File.file?(path)

        problems = []
        if File.size(path) > PHOTO_BYTES
          problems << "#{file}: #{label}: #{PHOTOS}/#{name} is #{File.size(path) / 1000} KB. A photo is committed at #{PHOTO_BYTES / 1000} KB or less. Run scripts/build_photos.py prepare on it."
        end
        sized = photos["manifest"][name]
        if sized.nil?
          problems << "#{file}: #{label}: #{PHOTOS}/#{name} has no sized copies yet. #{SIZES_STEP}"
        elsif sized["sha256"] != Digest::SHA256.file(path).hexdigest
          problems << "#{file}: #{label}: #{PHOTOS}/#{name} has changed since its sized copies were made. #{SIZES_STEP}"
        end
        problems
      end
    end

    def read_manifest(source)
      path = File.join(source, MANIFEST)
      return {} unless File.file?(path)

      data = JSON.parse(File.read(path, encoding: "utf-8"))
      data.is_a?(Hash) ? data : {}
    rescue JSON::ParserError
      {}
    end

    def problems(site)
      settings = site.data["site"]
      found    = settings_problems(settings)
      litters  = site.data["litters"]
      cats     = site.data["cats"].is_a?(Array) ? site.data["cats"].filter_map { |cat| cat["name"] if cat.is_a?(Hash) } : nil
      found.concat(litter_problems(litters, cats, site.time.to_date))
      # Without a list of litters every kitten would be reported for its litter. One message says it.
      return found unless litters.is_a?(Array)

      weeks  = settings.is_a?(Hash) && settings["go_home_age_weeks"].is_a?(Integer) ? settings["go_home_age_weeks"] : MIN_GO_HOME
      photos = { "root" => site.source, "manifest" => read_manifest(site.source) }
      statuses = site.data["statuses"].is_a?(Hash) ? site.data["statuses"] : {}
      found << "_data/statuses.yml is missing or is not a list of statuses." if statuses.empty?
      found.concat(kitten_problems(site.data["kittens"], litters, statuses, weeks, photos))
      found
    end

    # ---------- The lists the pages print ----------

    def paragraphs(text)
      text.to_s.split(%r!\n+!).map(&:strip).reject(&:empty?)
    end

    # title is the litter's own name, and heading is what a group of its kittens is
    # headed with: the name, or the birth date for kittens without a litter letter.
    def litter_view(litter, date_format)
      title = litter["lettered"] == false ? nil : "Litter #{litter["id"]}"
      born  = litter["born"]
      {
        "id"            => litter["id"],
        "anchor"        => "litter-#{Jekyll::Utils.slugify(litter["id"])}",
        "title"         => title,
        "heading"       => title || (born ? "Born #{born.strftime(date_format)}" : "A litter"),
        "born"          => born,
        "expected"      => litter["expected"]&.to_s,
        "collaboration" => litter["collaboration"] == true,
        "notes"         => paragraphs(litter["note"]),
      }
    end

    # The sized copies of one photo, as the picture element needs them.
    def photo_view(name, sized, baseurl)
      base   = "#{baseurl}/assets/photos/#{name.sub(%r!\.jpe?g\z!, "")}"
      widths = sized["widths"]
      shown  = widths.include?(960) ? 960 : widths.last
      {
        "src"         => "#{base}-#{shown}.jpg",
        "width"       => shown,
        "height"      => (sized["height"] * shown / sized["width"].to_f).round,
        "srcset_jpeg" => widths.map { |width| "#{base}-#{width}.jpg #{width}w" }.join(", "),
        "srcset_webp" => widths.map { |width| "#{base}-#{width}.webp #{width}w" }.join(", "),
      }
    end

    def kitten_view(kitten, litter, weeks, manifest, baseurl, date_format)
      born = litter["born"]
      {
        "name"         => kitten["name"],
        "anchor"       => Jekyll::Utils.slugify("#{kitten["name"]} #{litter["id"]}"),
        "sex"          => kitten["sex"],
        "color"        => kitten["color"],
        "status"       => kitten["status"],
        "here"         => kitten["status"] != PLACED,
        "born"         => born,
        "go_home"      => kitten["go_home_on"] || (born + (7 * weeks)),
        "litter"       => litter_view(litter, date_format),
        "notes"        => paragraphs(kitten["note"]),
        "pedigree_url" => kitten["pedigree_url"],
        "alt"          => "#{kitten["name"]}: #{kitten["color"]}, #{kitten["sex"]} kitten",
        "photos"       => Array(kitten["photos"]).map { |name| photo_view(name, manifest[name], baseurl) },
      }
    end

    # Groups kittens by litter, the newest litter first. Two litters born on one day
    # keep the order they have in _data/litters.yml.
    def by_litter(kittens, litters, date_format, also: [])
      order  = litters.each_with_index.to_h { |litter, index| [litter["id"], index] }
      groups = kittens.group_by { |kitten| kitten["litter"]["id"] }
      ids    = (groups.keys + also.map { |litter| litter["id"] }).uniq
      rows   = ids.map do |id|
        litter = litters.find { |item| item["id"] == id }
        litter_view(litter, date_format).merge("kittens" => groups[id] || [])
      end
      rows.sort_by { |row| [-row["born"].jd, order[row["id"]]] }
    end

    def lists(site)
      settings = site.data["site"]
      litters  = site.data["litters"]
      weeks    = settings["go_home_age_weeks"]
      manifest = read_manifest(site.source)
      baseurl  = site.config["baseurl"].to_s
      dates    = site.config["date_format"]
      by_id    = litters.to_h { |litter| [litter["id"], litter] }
      kittens  = site.data["kittens"].map { |kitten| kitten_view(kitten, by_id[kitten["litter"]], weeks, manifest, baseurl, dates) }

      here, home = kittens.partition { |kitten| kitten["here"] }
      with_kittens = kittens.map { |kitten| kitten["litter"]["id"] }.uniq
      closed   = litters.select { |litter| litter["placed"] == true }
      upcoming = litters.reject { |litter| with_kittens.include?(litter["id"]) || litter["placed"] == true }
      upcoming = upcoming.sort_by { |litter| litter["born"] ? [0, litter["born"].jd] : [1, litter["expected"].to_s] }

      in_gallery = settings["earlier_listings"] == "gallery"
      {
        "available"     => here.select { |kitten| kitten["status"] == "available" },
        "waitlist_only" => here.select { |kitten| kitten["status"] == "waitlist_only" },
        "reserved"      => here.select { |kitten| HELD.include?(kitten["status"]) },
        "upcoming"      => upcoming.map { |litter| litter_view(litter, dates) },
        "earlier"       => in_gallery ? [] : by_litter(home, litters, dates, also: closed),
        "gallery"       => in_gallery ? by_litter(kittens, litters, dates, also: closed) : by_litter(here, litters, dates),
        "gallery_holds" => in_gallery ? "every kitten" : "the kittens that are still here",
        "need_photo"    => here.select { |kitten| kitten["photos"].empty? }.map { |kitten| kitten["name"] },
        "total"         => kittens.size,
      }
    end

    module Filters
      # A date in the one format the site uses, set in _config.yml: October 30, 2026.
      def long_date(input)
        date = input.is_a?(String) ? Date.parse(input) : input
        unless date.respond_to?(:strftime)
          page = @context.registers[:page] && @context.registers[:page]["url"]
          Winterfell.stop_build("Dates", ["#{page || "A page"} prints a date with long_date, but was given #{input.inspect}."])
        end
        date.strftime(@context.registers[:site].config["date_format"])
      end

      # An expected month:  "2027-03" becomes March 2027.
      def month_year(input)
        Date.strptime(input.to_s, "%Y-%m").strftime("%B %Y")
      end
    end
  end

  class KittenDataGenerator < Jekyll::Generator
    safe true
    priority :high

    def generate(site)
      problems = KittenData.problems(site)
      Winterfell.stop_build("Data", problems) unless problems.empty?

      site.data["kitten_lists"] = KittenData.lists(site)
      lists = site.data["kitten_lists"]
      Jekyll.logger.info "Data:", "#{lists["total"]} kittens in #{site.data["litters"].size} litters. " \
                                  "#{lists["available"].size} available, #{lists["need_photo"].size} still here without a photo."
    end
  end
end

Liquid::Template.register_filter(Winterfell::KittenData::Filters)
