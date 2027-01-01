# Invariants

How the code must behave, one rule per line, with the test that enforces it. Loosening a rule is a reviewed decision.
This file starts with family mode's tree (2026-11-30); the older rules are in CONTRIBUTING.md and their tests.

## The public build

- The default build writes exactly the files in `tests/fixtures/public-build.sha256`, each with its hash
  (`test_public_build.py::test_the_public_build_is_byte_for_byte_the_manifests`).
- Every public page links only the site's own stylesheet, and a public build has no person page, `/people` or
  `/family-tree/all` (`test_family_mode_pages.py::test_every_public_page_links_only_the_sites_own_stylesheet`,
  `::test_every_person_has_a_page_and_public_mode_has_none`).
- The public build shows no family: no tree page, no person, no family name or title in any file it ships (pages,
  stylesheet, `_redirects`, `_headers`), no id selector in its stylesheet, the invitation to sign in on the family site
  and the old tree addresses sent there by 301
  (`test_build_settings.py::test_the_public_site_shows_no_family`).

## The look of both sites (`site/src/river/`)

The design and its reasons: [docs/decisions/2026-12-31-the-river-design.md](decisions/2026-12-31-the-river-design.md), and
for the family site [docs/decisions/2026-12-31-the-river-design-of-the-family-site.md](decisions/2026-12-31-the-river-design-of-the-family-site.md).

- The family site wraps the shared frame and home page through the `@home` and `@page` aliases. Nothing in `river/`
  imports from `family/`: a public page links only the public stylesheet
  (`test_family_mode_pages.py::test_every_public_page_links_only_the_sites_own_stylesheet`), and the public build is the
  recorded one, byte for byte (`test_public_build.py`).
- Every pair of words and ground keeps 4.5:1 and every focus ring 3:1, in light and dark
  (`test_colour_contrast.py::test_text_keeps_aa`, `::test_lines_and_focus_keep_three_to_one`).
- Every size of letters still doubles by 500% zoom
  (`test_type_scale.py::test_every_size_doubles_by_500_percent_zoom`).
- Its fonts are the pinned ones and hold every character its words use (`test_site_fonts.py`).
- On a phone the menu opens and closes by finger and keyboard, Escape gives its button the focus back, and each link
  brings its section into sight; every link of the menu and the footer is 44 px high there, and a footer link at least
  24 px on a computer (`site/scripts/menu.mjs`, on both builds in CI's Accessibility job).
- Every public page with a canonical address has one card for shared links, in the page's own words, and the 404 has none
  (`test_build_settings.py::test_every_public_page_has_one_card_and_its_picture_is_as_the_tags_say`). On the family site
  only the sign-in page has one, so no card holds a person's name (`::test_only_the_family_sites_sign_in_page_has_a_card`).

## Family mode's stylesheet (`site/src/family/family.css`)

- Every class on a family page is defined in that page's stylesheets
  (`test_family_mode_pages.py::test_every_class_on_a_family_page_is_defined_in_its_stylesheets`).
- Every family page loads one stylesheet, the river's and the family's in one file (the same test).
- On the pages with the bar at the bottom of a phone, nothing that gets the focus or that a link leads to ends under it
  (`site/scripts/menu.mjs`).
- A scheme that the switch fixes against the device's own reaches the name and the photos too (`site/scripts/menu.mjs`).

## Family mode's tree page

- The heading is "Our family tree" and the description names every family
  (`::test_the_heading_and_description_are_family_modes`).
- A skip link leads to the families (`::test_a_skip_link_leads_to_the_families`).
- The generations follow the creator's ancestors, even where an elder had several children
  (`::test_the_generations_follow_the_creators_line_where_an_elder_had_two_children`).
- Every other member with children has a closed branch with "<Name>'s family" and its counts; branches nest three
  deep, then a link leads to the person's page (`::test_every_other_member_with_children_has_a_closed_branch_with_counts`,
  `::test_branches_nest_three_deep_then_link_to_the_persons_page`).
- An unnamed person reads "<Name>'s partner", never husband or wife, and never "Living, kept private"
  (`::test_an_unnamed_partner_reads_by_relationship_never_husband_or_wife`).
- The creator's card reads "Creator of the family tree", never "Keeper of the roots"
  (`::test_the_creator_card_and_never_the_keepers_words`).
- Each group of children says whose they are, by the parents that the children's records hold, and with one parent by one
  name (`::test_a_heading_names_the_recorded_parents_of_the_children_under_it`).
- Only the creator's ancestors are on the line, and a screen reader hears it
  (`::test_the_line_is_said_for_the_creators_ancestors_only`).
- A partner shows the family they come from (`::test_a_partner_shows_the_family_they_come_from`).
- Only families holding the creator or an ancestor (or no partner's family) are sections, each with a link under the key; every couple
  where one joins another is listed, with a link that reaches it (`::test_the_links_name_only_the_top_level_families`,
  `::test_every_join_between_top_level_families_is_listed_and_links_to_its_couple`).
- Any other family opens once, closed, under the card of the first partner from it, keeping the nesting rule; a later
  partner links to it; a "from" badge and a breadcrumb lead to where it is (`::test_a_partners_own_family_opens_as_a_branch_under_their_card`,
  `::test_a_second_partner_from_the_same_family_links_to_its_branch`, `::test_a_family_branch_keeps_the_nesting_rule`,
  `::test_a_from_badge_links_to_the_family_or_its_roots_page`, `::test_a_breadcrumb_leads_to_a_branch_familys_branch`).
- The links to the families wrap, never scrolling sideways
  (`::test_the_links_to_the_families_wrap_rather_than_scroll_sideways`).
- `/family-tree/all` opens every branch and links back (`::test_the_all_page_opens_every_branch_and_links_back`).
- No page names a former partner without consent (`::test_no_page_names_a_former_partner_without_consent`).

## Person pages and Everyone

- Every person has a page at `/people/<id>` (`::test_every_person_has_a_page_and_public_mode_has_none`).
- A person page has a breadcrumb, "Back to <creator>" (for someone not linked) except on the creator's own, "See in the tree" and Everyone;
  then parents, partner, brothers and sisters, and children (`::test_a_person_page_has_a_breadcrumb_and_the_ways_on`,
  `::test_a_person_page_shows_parents_partner_children_and_siblings`).
- "See in the tree" leads to the person's own card in the family they were born into, or beside their partner
  (`::test_see_in_the_tree_leads_to_the_persons_own_card`).
- The numbers beside the name count children, grandchildren, and brothers and sisters, each only when not zero, and an empty
  Children section is left out (`::test_the_numbers_show_only_what_is_not_zero`, `::test_an_empty_children_section_is_left_out`).
- On the creator's own page "Creator of the family tree" shows once
  (`::test_the_creator_badge_shows_once_on_the_creators_own_page`).
- `/people` lists each person once by name, the unnamed at the end, and each letter of its index has its section
  (`::test_a_person_is_once_in_the_list_by_name_the_unnamed_at_the_end`,
  `::test_the_list_by_name_has_a_working_letter_index`); `/families` holds everyone by family and generation, with a link to
  each family (`::test_the_list_by_family_names_everyone_and_links_to_each_family`).
- Both lists say "about" where the record does (`::test_both_lists_say_about_where_the_record_does`).
- A family build passes the built-site check (`::test_the_family_build_passes_the_built_site_check`).

## Men, women and not recorded (family mode)

Why they are told apart: the addendum of
[docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md](decisions/2026-11-30-family-mode-tree-and-person-pages.md).

- Every row on the tree and the all-open page, the living, the deceased and the creator alike, carries `data-gender`, a leaf
  in its colour (teal for a man, red for a woman, grey when not recorded) and hidden "man", "woman" or "gender not
  recorded" (`::test_each_row_shows_its_gender_by_leaf_and_hidden_text`); an unnamed partner is not recorded, and their
  leaf has no letter (`::test_the_unnamed_partner_is_not_recorded_and_has_no_letter`).
- No row carries a role word (the same test, and `::test_no_role_words_on_any_row`).
- A person's page and both lists show and say it too
  (`::test_the_person_page_and_both_lists_show_and_say_the_gender`).
- A woman's leaf has two lines round it, a man's one and "not recorded" a dashed one, on every page
  (`::test_the_leaves_are_told_apart_without_colour`).
- The tree, the all-open page, person pages and both lists show the key: "Man", "Woman", "Not recorded", each with
  its colour and shape (`::test_the_key_names_the_three`).
- Each of the three colours has at least 4.5:1, as a letter needs, on every ground a row can have, in light and in dark
  (`test_colour_contrast.py::test_the_family_sites_text_keeps_aa`).

## The review of the live site (family mode)

The design, its sources and its numbers: the second addendum of
[docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md](decisions/2026-11-30-family-mode-tree-and-person-pages.md).

- No page of either build, in either language, holds Husband, Wife, Son, Daughter, keeper or a Tamil role word
  (`test_build_settings.py::test_no_page_in_either_mode_holds_a_role_word`); family rows are checked again
  (`::test_no_role_words_on_any_row`, `::test_no_role_words_on_any_person_page`); someone unnamed reads
  "<Name>'s partner", never by a living person's name in public mode
  (`test_build_settings.py::test_an_unnamed_partner_reads_by_the_person_they_joined`); unknown years read "Years not
  recorded" (`::test_unknown_years_read_years_not_recorded`).
- The person born into a family has the main row and their partner a row or a line under it, "Joined the family" or
  "with", and their family, on both tree pages, in a partner's own family, on person pages and in the list by family
  (`::test_the_born_in_person_is_the_main_card_and_the_partner_joined`, `::test_in_a_partners_own_family_they_are_born_in`,
  `::test_a_person_page_marks_the_partner_joined`, `::test_the_list_by_family_puts_each_partner_under_the_person_they_joined`).
- A child count says "known" unless the list is marked complete, in the headings over children, the branches, person pages
  and their numbers; brothers and sisters follow the parents' list and are left out when there are none
  (`::test_counts_say_known_unless_the_list_is_complete`, `::test_a_person_page_counts_children_the_same_way`,
  `::test_brothers_and_sisters_are_left_out_when_there_are_none`,
  `::test_brothers_and_sisters_say_known_unless_the_parents_list_is_complete`).
- A card shows the actual birth year, the official one where it differs, and "turns N this year" on one line for the
  living with an exact year (`::test_birth_years_show_the_actual_and_official_year_and_the_age`,
  `::test_turns_n_this_year_never_breaks_across_lines`).
- Name links and branch controls are 44 px tall on phones and at least 24 px elsewhere (`site/scripts/menu.mjs`).
- The page for an account that is not on the list names the creator, never the keeper
  (`::test_the_page_for_an_unknown_account_names_the_creator`).
- To someone not linked to a person in the tree, a person page says how the person relates to the creator, by blood, through the creator's partner, or as a partner,
  and says nothing where nothing can be worked out (`::test_a_person_page_says_how_they_relate_to_the_creator`,
  `::test_no_relation_line_where_none_can_be_worked_out`).
- A person without a partner has no partner section (`::test_someone_without_a_partner_has_no_partner_section`).

## Words, the switch and the sign

The design, its sources and its numbers: [docs/decisions/2026-12-02-genealogy-creator-and-locked-hearts.md](decisions/2026-12-02-genealogy-creator-and-locked-hearts.md);
the couple sign: [docs/decisions/2026-12-05-the-infinity-sign-joins-two-partners.md](decisions/2026-12-05-the-infinity-sign-joins-two-partners.md).

- The home description says genealogy, and the Vergalin Backup clause is unchanged
  (`test_build_settings.py::test_the_home_descriptions_say_genealogy`).
- The site is in English: neither build has a Tamil page or a language switch, and the old Tamil addresses answer 301
  with the English pages (`test_build_settings.py::test_neither_build_has_a_tamil_page_or_a_language_switch`,
  `::test_the_old_tamil_addresses_redirect`).
- Tamil appears only as a name, and every Tamil word sits inside `lang="ta"`; Salem district and Tamil Nadu show their
  Tamil names beside their English ones (`::test_every_tamil_word_is_inside_lang_ta`,
  `::test_the_place_names_are_in_both_scripts`).
- The public site names only Salem district, Tamil Nadu, as where the family comes from, and the Mettur Dam: no
  built file names another place in the district, with one exception by the maintainer's decision: the line beside the
  peacock names one place more, as a place only, once on the home page and nowhere else, documents included
  (`::test_the_public_build_names_only_salem_district`).
- On the family site a person's Tamil name, where their record has one, shows after the English, inside `lang="ta"`,
  wherever the person is named in their own right: tree, couples and branches, the person page's heading, both
  lists and the home preview. A person without one shows no empty element, and no family page has Tamil outside
  `lang="ta"` (`test_family_mode_pages.py::test_a_tamil_name_shows_with_the_english_wherever_the_person_is_named`,
  `::test_a_person_without_a_tamil_name_shows_no_empty_element`,
  `::test_every_tamil_word_on_the_family_site_is_inside_lang_ta`).
- Family mode's home preview tells a man from a woman by hidden words
  (`::test_the_home_preview_tells_gender_by_hidden_words`).
- The couple sign is an infinity sign, one path in the text colour, decoration beside a couple and an image named
  "Infinity sign" once in the key; no page has the hearts (`test_build_settings.py::test_the_couple_sign_is_an_infinity_sign`).
- In family mode a former partner's couple, and only that one, has the sign with a break, and the key names it once
  (`test_build_settings.py::test_a_former_partner_gets_the_sign_with_a_break`).

## Every relative's own place (family mode)

The design, the markup and its numbers: [docs/decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md](decisions/2026-12-02-every-relative-sees-the-tree-from-their-own-place.md).
The tests are `tests/test_family_viewers.py`'s.

- Everyone's line to every viewer is the hand-written table's, `tests/fixtures/tree/viewers-kinship.txt`
  (`::test_every_pair_reads_as_the_hand_written_table_says`), each with its inverse where both have a line
  (`::test_each_relation_has_its_inverse`); of two routes, the fewest partner links
  (`::test_of_two_ways_the_one_with_the_fewest_partner_links_is_said`).
- A line has at most three possessive steps and two partner links; past that it reads by family, and a viewer's own
  family is never named to them (`::test_a_line_has_at_most_two_partner_links_and_three_possessive_steps`).
- No viewpoint holds a role word, grandson, granddaughter or "-in-law"
  (`::test_no_viewpoint_holds_a_role_word_or_in_law`).
- The path under "How you are related" agrees with the line above it, step by step, and stands only where that line names two
  steps or more (`::test_the_path_agrees_with_the_line_above_it`).
- The creator's lines and links say the words and lead to the addresses they had before viewers:
  `tests/fixtures/tree/creator-view.json` (`::test_the_creators_lines_and_links_say_and_lead_where_they_always_did`).
- A viewer's element is hidden in the build and the creator's view is not
  (`::test_every_viewers_element_is_hidden_and_the_creators_version_is_not`); words not for one viewer are shown and
  followed by theirs (`::test_words_not_for_a_viewer_are_shown_and_have_their_own_version`); no marked element is
  inside another (`::test_no_marked_element_is_inside_another`).
- Only the living are viewers (`::test_only_the_living_are_viewers`); the sign-in pages, the privacy pages and the 404
  hold no mark (`::test_pages_outside_the_tree_hold_no_mark`).
- "You" is on the viewer's own cards only (`::test_the_viewer_is_marked_you_on_their_own_cards_only`), the ways on lead
  to them (`::test_the_ways_on_lead_to_the_viewer`), the way around holds each viewer's own page and no one else's
  (`::test_the_way_around_has_the_viewers_own_page_for_viewers_only`), the home and tree pages welcome them, in the hero on the home page
  (`::test_the_tree_and_home_pages_welcome_the_viewer`), and only their own page says "your"
  (`::test_the_viewers_own_page_speaks_to_them_and_others_pages_do_not`).
- Viewers' elements stay within a cap of bytes a viewer (`::test_each_viewers_elements_stay_small`) and use only their
  page's stylesheets (`::test_every_class_on_a_marked_element_is_in_its_pages_stylesheets`).

## Light and dark, and the switch

The rules, their sources and the switch's form: [docs/decisions/2026-12-01-space-glass-and-two-schemes.md](decisions/2026-12-01-space-glass-and-two-schemes.md).

- Every colour token is written once for light and dark, the page follows the device (`color-scheme: light dark`),
  and `data-scheme` fixes one scheme (`test_colour_contrast.py::test_every_colour_is_written_once_for_both_schemes`).
- On the family site's own grounds, a row, a card, the creator's line and the row that a link led to, every text pair keeps
  4.5:1 and every edge that means something, the streams and the focus ring 3:1, in both schemes
  (`test_colour_contrast.py::test_the_family_sites_text_keeps_aa`, `::test_the_family_sites_lines_keep_three_to_one`).
- Every family page, the sign-in pages included, has the Device, Light and Dark switch, built with Device pressed, and
  posts back to the page's own address, without `.html` (`test_family_mode_pages.py::test_every_family_page_has_the_switch_posting_back_to_its_own_address`).
- On phones the switch is in the menu, and the header stays one row
  (`::test_the_switch_is_in_the_header_and_on_phones_in_the_menu`); a public page has no switch (`::test_a_public_page_has_no_switch`).
- A family page's forms are its switch's (once on a sign-in page, in the header and the menu elsewhere) and, on the
  sign-out page, the sign-out form (`test_build_settings.py::test_the_forms_are_the_sign_out_page_s_and_each_page_s_scheme_switch`);
  the built-site check allows the switch's forms only in a family build, at most two per page
  (`test_check_built_site.py::test_a_family_page_may_hold_the_scheme_switch_in_its_header_and_menu`,
  `::test_any_other_scheme_form_on_a_family_page_fails`, `::test_a_public_build_holds_no_scheme_switch`).
- Family pages need `form-action 'self'` from the host that serves them; the public site keeps `form-action 'none'`
  (`scripts/check-headers.py` pins the public policy; the host's own tests pin the family one).

## Birth dates: years only

- No file, path or commit message, and no pull request's commits, title or description, holds a full date within 40
  characters of a birth word, in English or Tamil; a date elsewhere is allowed. A finding says where, never the date
  (`test_check_birth_dates.py`, every test). The hooks and CI run it
  (`::test_the_hooks_run_it_at_commit_in_ci_and_on_the_message`, `::test_ci_checks_the_pull_requests_commits_and_text`).
- A full date with a four-figure year before 2025 is refused in all of these, birth word or not; a two-figure year only
  near a birth word (`::test_a_full_date_before_2025_needs_no_birth_word`, `::test_the_last_refused_year_is_2024`,
  `::test_a_two_figure_year_needs_a_birth_word`). It passes only as a listed made-up example under `tests/`, on a file's
  line that ends with `allowed-date:` and why, or in a lockfile or licence text that `pyproject.toml` lists; never near a
  birth word, in a path, a commit message or a pull request (`::test_the_made_up_dates_pass_this_rule_under_tests_only`,
  `::test_a_marked_citation_passes`, `::test_a_marker_needs_its_name_and_a_reason`,
  `::test_a_marker_ends_the_dates_own_line`, `::test_a_marker_never_allows_a_date_near_a_birth_word`,
  `::test_a_listed_file_passes_this_rule_and_only_it`, `::test_the_list_names_only_lockfiles_and_licence_texts`,
  `::test_a_message_is_checked_and_holds_no_marker`, `::test_a_pull_request_is_checked_and_holds_no_marker`).
- The check and the pattern are the same files wherever they are used (`::test_a_shared_file_matches_its_recorded_sha256`).
- In the made-up trees a year is four figures, or null for someone who has died; a person who has died carries
  only the listed fields; no text or key is a full date (`test_family_tree.py::test_every_made_up_file_holds_years_only`, `::test_a_field_for_a_day_or_a_month_fails`,
  `::test_a_year_that_is_not_four_figures_fails`, `::test_a_full_date_in_any_text_fails`).
- No built page holds a full date, in text or attributes, but the privacy pages' own inside `<time>`
  (`test_check_built_site.py::test_a_full_date_on_a_page_fails_and_is_not_shown`,
  `::test_a_date_inside_time_passes_on_the_privacy_page_only`,
  `::test_a_date_outside_time_fails_on_a_privacy_page_too`, `::test_numbers_that_draw_and_name_files_are_not_dates`).

## Accessibility (every page, both modes)

The rules and why: [the accessibility baseline](decisions/2026-12-05-a-measured-accessibility-baseline.md). The checker
is `site/scripts/accessibility.mjs`; CI's Accessibility job runs it on the public build and on family mode's made-up
tree, and `tests/test_accessibility.py` (marker `browser`) proves each rule fails when broken.

- Every built page, the 404 page and the last one included, passes axe-core's `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`
  and `wcag22aa` rules in light and dark at 1440 and 390 px, with no rule disabled
  (`test_accessibility.py::test_the_good_page_passes`, `::test_an_image_without_alt_fails_axe`,
  `::test_every_page_is_checked_the_404_page_and_the_last_one_too`,
  `::test_a_colour_that_fails_only_in_dark_is_found_in_dark`,
  `::test_a_fault_shown_only_on_phones_is_found_at_the_phone_width`, `::test_a_target_too_small_fails_the_wcag_2_2_rule`).
- At 320 px no page scrolls sideways and no text is clipped by hidden or clipped overflow, in either scheme
  (`::test_a_page_wider_than_320_px_fails_reflow`, `::test_text_clipped_by_hidden_overflow_fails_reflow`,
  `::test_text_clipped_by_overflow_clip_fails_too`).
- Zoomed to 200% from 1440 and 1280 px, no page scrolls sideways or clips text
  (`::test_a_layout_that_breaks_only_at_200_percent_fails`); every heading and paragraph reaches twice its 100% size
  at some zoom level up to 500%, from 1440, 1280 and 390 px (`::test_text_sized_only_in_vw_never_doubles`,
  `::test_text_that_grows_less_than_twice_by_500_percent_fails`,
  `::test_text_that_doubles_only_at_500_percent_passes_and_says_so`).
- Every type size's largest value is at most 2.5 times its smallest
  (`test_type_scale.py::test_every_size_doubles_by_500_percent_zoom`, `::test_a_size_wider_than_two_and_a_half_times_fails`).
- Every page's first focusable element, read from its built HTML, is the skip link to `#main`, and the page has one
  `<main id="main">` (`test_accessibility.py::test_every_page_is_read_for_its_skip_link_and_main_without_a_browser`). On the first page of
  each group sharing the language, the link's markup and the element after it, the first Tab focuses the skip link,
  hidden before it has focus, then shown in the viewport above everything else; after Enter, Tab lands in main
  (`::test_the_keyboard_check_runs_once_per_language`, `::test_the_keyboard_check_runs_once_per_layout`,
  `::test_a_page_without_a_skip_link_fails`, `::test_a_skip_link_after_another_link_fails`,
  `::test_a_skip_link_shown_before_focus_fails`, `::test_a_focused_skip_link_off_screen_fails`,
  `::test_a_focused_skip_link_under_the_header_fails`, `::test_a_main_without_its_id_fails`,
  `::test_a_skip_link_whose_target_is_outside_main_fails`).
- Once its colours stop changing (polled frame by frame, never a fixed wait), the focused skip link passes axe's
  color-contrast rule, in light and dark, at both widths on each page the keyboard check visits
  (`::test_a_focused_skip_link_that_fails_contrast_fails`,
  `::test_a_focused_skip_link_that_fails_only_in_dark_is_found_in_dark`,
  `::test_a_skip_link_is_measured_after_its_colours_stop_fading`,
  `::test_a_skip_link_whose_colours_never_settle_fails`).
- With `--tree`, the first person page of each kind in the tree file (creator, unnamed, former partner, deceased,
  living) gets every check, the other person pages (the same template) are not opened in the browser, and a kind with
  no page fails (`::test_the_full_set_runs_on_the_first_person_page_of_each_kind`,
  `::test_a_kind_with_no_page_fails`, `::test_a_sampled_person_page_keeps_every_check`,
  `::test_the_other_person_pages_are_not_opened`, `::test_without_a_tree_every_person_page_gets_every_check`).
- CI's Accessibility job runs its browser work only when a pull request touches `site/`, the tree fixtures, the
  checker's tests, `.nvmrc` or `ci.yml`, and the checker's own tests only when it touches the checker, its packages,
  `.nvmrc`, `.python-version`, `tests/conftest.py` or the pytest settings; a push to main runs everything, and skipped steps leave the job passing
  (`test_ci_workflow.py`, every test).
- Each run names Chrome's and playwright-core's versions; a Chrome ahead of the Chromium playwright-core is built for
  gives a GitHub warning and the run goes on; a Chrome that does not start fails in one line with the update step
  (`::test_it_prints_chromes_and_playwrights_versions`, `::test_a_chrome_ahead_of_playwright_warns_and_goes_on`,
  `::test_a_chrome_that_does_not_start_fails_in_one_line_with_the_update_step`).
- Ruff flags `@contextmanager` on a function annotated `-> Iterator` (UP052, the one preview rule turned on), which
  the pinned mypy's bundled stubs miss; ruff in CI fails on it.
- Both OSV-Scanner jobs may only read the repository and run the scanner image by digest, and a pull request is
  scanned when it changes a lockfile, its exceptions (`osv-scanner.toml`) or an OSV workflow
  (`test_osv_scanner_workflow.py`, every test); the gate's `needs` is `test_gate_summary.py`.
- After every deploy, every built page on the live site answers 200 without following a redirect, holds exactly the
  built bytes and no script, and carries the seven headers with the expected policy; an unknown address answers 404;
  a finding names the page and the header (`test_check_live_site.py`, every test). The check tries 10 times, 30
  seconds apart (`::test_it_tries_again_until_the_deploy_settles`,
  `::test_the_defaults_are_ten_attempts_thirty_seconds_apart`).
- That check runs after the deploy job, with read access only and no secret or environment
  (`test_deploy_workflow.py::test_the_live_check_runs_after_the_deploy_with_read_access_only`).
