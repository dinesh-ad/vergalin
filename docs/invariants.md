# Invariants

How the code must behave, one rule per line, with the test that enforces it. Loosening a rule is a reviewed decision.
This file starts with family mode's tree (2026-11-30); the older rules are in CONTRIBUTING.md and their tests.

## The public build

- The default build writes exactly the files in `tests/fixtures/public-build.sha256`, each with its hash
  (`test_public_build.py::test_the_public_build_is_byte_for_byte_the_manifests`).
- Every public page links only the site's own stylesheet, and a public build has no person page, `/people` or
  `/family-tree/all` (`test_family_mode_pages.py::test_every_public_page_links_only_the_sites_own_stylesheet`,
  `::test_every_person_has_a_page_and_public_mode_has_none`).

## Family mode's stylesheet (`site/src/family/family.css`)

- Every class on a family page is defined in that page's stylesheets
  (`test_family_mode_pages.py::test_every_class_on_a_family_page_is_defined_in_its_stylesheets`).
- Its layers come in the site's order, and no rule sits outside a layer
  (`::test_the_family_stylesheet_sits_in_the_sites_own_layers`).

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
- Only the creator's ancestors carry the line badge (`::test_the_line_badge_is_on_the_creators_ancestors_only`).
- A partner shows the family they come from (`::test_a_partner_shows_the_family_they_come_from`).
- Only families holding the creator or an ancestor (or no partner's family) are sections in the bar; every couple
  where one joins another is listed, with a link that reaches it (`::test_the_family_bar_lists_only_the_top_level_families`,
  `::test_every_join_between_top_level_families_is_listed_and_links_to_its_couple`).
- Any other family opens once, closed, under the card of the first partner from it, keeping the nesting rule; a later
  partner links to it; a "from" badge and a breadcrumb lead to where it is (`::test_a_partners_own_family_opens_as_a_branch_under_their_card`,
  `::test_a_second_partner_from_the_same_family_links_to_its_branch`, `::test_a_family_branch_keeps_the_nesting_rule`,
  `::test_a_from_badge_links_to_the_family_or_its_roots_page`, `::test_a_breadcrumb_leads_to_a_branch_familys_branch`).
- The family bar wraps, never scrolling sideways (`::test_the_family_bar_wraps_rather_than_scrolling_sideways`).
- A branch's pill and "See ..." link shrink to their column (fit-content, never max-content), so deep branches fit a
  phone (`::test_a_branch_pill_shrinks_to_its_column`).
- `/family-tree/all` opens every branch and links back (`::test_the_all_page_opens_every_branch_and_links_back`).
- No page names a former partner without consent (`::test_no_page_names_a_former_partner_without_consent`).

## Person pages and Everyone

- Every person has a page at `/people/<id>` (`::test_every_person_has_a_page_and_public_mode_has_none`).
- A person page has a breadcrumb, "Back to <creator>" except on the creator's own, "See in the tree" and Everyone;
  then parents, the couple, children, and brothers and sisters (`::test_a_person_page_has_a_breadcrumb_and_the_ways_on`,
  `::test_a_person_page_shows_parents_couple_children_and_siblings`).
- "In numbers" shows Children, Grandchildren, and Brothers and sisters, each only when not zero, and an empty
  Children section is left out (`::test_in_numbers_shows_only_what_is_not_zero`, `::test_an_empty_children_section_is_left_out`).
- On the creator's own page "Creator of the family tree" shows once
  (`::test_the_creator_badge_shows_once_on_the_creators_own_page`).
- Everyone lists each person once by family and generation, every named person from A to Z, and each letter of its
  index has its section (`::test_everyone_lists_each_person_once_with_a_working_letter_index`).
- A family build passes the built-site check (`::test_the_family_build_passes_the_built_site_check`).

## Men, women and not recorded (family mode)

The design and its numbers: the addendum of
[docs/decisions/2026-11-30-family-mode-tree-and-person-pages.md](decisions/2026-11-30-family-mode-tree-and-person-pages.md).

- Every row on the tree and the all-open page carries `data-gender`, a left edge in its colour (teal for a man, red
  for a woman, stone when not recorded), its avatar's ring, and hidden "man", "woman" or "gender not recorded"
  (`::test_each_row_shows_its_gender_by_edge_ring_and_hidden_text`); an unnamed partner is not recorded
  (`::test_the_unnamed_partner_is_not_recorded`).
- The deceased keep their tinted avatar and role word and gain the edge; the creator keeps the gold ring and gains the
  edge (`::test_the_deceased_keep_their_avatar_and_gain_the_edge`,
  `::test_the_creator_keeps_the_gold_ring_and_gains_the_edge`).
- A living person carries no role word (`::test_a_living_person_with_a_gender_carries_no_role_word`).
- A person page's header and each Everyone entry say the gender to screen readers
  (`::test_the_person_page_and_everyone_say_the_gender_to_screen_readers`).
- A woman's ring is double, a man's single and "not recorded" dashed, living or deceased, on every page
  (`::test_a_woman_has_a_double_ring_a_man_a_single_one_and_not_recorded_a_dashed_one`).
- The tree, the all-open page, person pages and Everyone show the legend: "Man", "Woman", "Not recorded", each with
  its colour and shape (`::test_the_colour_legend_names_the_three`).
- Each of the three colours has at least 3:1 against a card and against sand
  (`::test_the_three_colours_pass_non_text_contrast_on_a_card`).
