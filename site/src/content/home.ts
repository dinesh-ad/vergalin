// The home page's words, for both looks: the public site's (src/river/Home.astro) and the family site's
// (src/components/Home.astro) each show those their design has room for. The site is in English; Tamil appears only where it is a name, each shown inside lang="ta":
// Salem district and Tamil Nadu, with their Tamil Wikipedia spellings, and the Tamil word the name comes from
// (docs/decisions/2026-12-05-an-english-site-with-tamil-names.md). The Vergalin Backup text is the app's description
// that Google's verification reads: change it only on purpose.
export const home = {
  en: {
    title: "Vergalin, of the roots",
    description:
      "Vergalin, of the roots: the family's home on the web, its genealogy and family tree, and the home of Vergalin Backup.",
    eyebrow: "The family's home on the web",
    hero: "Of the roots.",
    placeTag: ["Tamil Nadu", "தமிழ்நாடு"],
    lead: "Vergalin keeps our family's story: the people who came before us, the land we come from, and what we pass on to those who come after.",
    seeTree: "See the family tree",
    seePlace: "Where we come from",
    nameEyebrow: "Our name",
    nameHeading: "A tree stands because of the roots no one sees.",
    // Shown as: Vergalin comes from the Tamil <வேர்களின்> (vērkaḷin): <வேர்>, root, made plural, then “of the”. ...
    nameText: {
      before: "Vergalin comes from the Tamil ",
      name: "வேர்களின்",
      sound: " (vērkaḷin): ",
      root: "வேர்",
      after: ", root, made plural, then “of the”. Together: of the roots.",
    },
    placeEyebrow: "Where we come from",
    placeHeading: "Where the Kaveri meets the plains",
    placeText:
      "Our family's roots are in Salem district, Tamil Nadu, where the Mettur Dam, finished in 1934, holds back the Kaveri as it leaves the hills.",
    // Where the family comes from: its English name and its Tamil name. Tamil Nadu, under it, is placeTag.
    origin: ["Salem district", "சேலம் மாவட்டம்"],
    damCaption: "The Mettur Dam on the Kaveri.",
    // A few things the district is known for, one line each, every one from the sources below; no dates, numbers or
    // rankings, which sources disagree on and which age. `photo` names a picture in each look's Home.astro, or null:
    // the dam's is the large picture.
    districtEyebrow: "What our district is known for",
    districtHeading: "Salem district",
    // The public site's own two lines. The place named in the first stands there and nowhere else, as a place only
    // (docs/invariants.md; tests/test_build_settings.py).
    peacocks: "In Mecheri, peacocks are a familiar sight.",
    knownFor: "What Salem district is known for",
    highlights: [
      {
        name: "Mangoes",
        text: "The Malgoa mango is the pride of Salem, which is also called the Mango City.",
        photo: "mangoes",
        alt: "Ripe red and yellow mangoes in a cloth bag.",
      },
      {
        name: "Steel",
        text: "The Salem Steel Plant makes stainless steel, and Salem is called the Steel City.",
        photo: "steelPlant",
        alt: "The gate of the Salem Steel Plant: a tall black arch bearing the plant's name, among trees.",
      },
      {
        name: "Sago",
        text: "Cassava fields supply the sago factories, and no other part of Tamil Nadu has as many.",
        photo: "cassava",
        alt: "A basket of freshly cut cassava roots, brown outside and white inside, with cassava leaves behind.",
      },
      {
        name: "Yercaud",
        text: "A hill station in the Shevaroy Hills, above Salem.",
        photo: "yercaud",
        alt: "Wooded hills near Yercaud, with a road winding down the slopes and the plains far below.",
      },
      {
        name: "The Mettur Dam",
        text: "It holds back the Kaveri where the river leaves the hills; each year its gates open to water the delta's fields, and the power stations beside it, hydroelectric and coal-fired, feed the state's grid.",
        photo: null,
        alt: "",
      },
    ],
    damDawnAlt:
      "The Mettur Dam at dawn: a long stone dam across the Kaveri with a wide reservoir behind it, water pouring from one sluice into the river below, and misty hills on the horizon.",
    damGatesAlt:
      "The Mettur Dam with its sluice gates open: white water pours through a row of stone arches into the river below, with the wide reservoir behind and misty hills beyond.",
    damGatesCaption: "The Mettur Dam with its gates open.",
    // Each source by its site's name, the link on the name; Wikipedia's five by article, so each link says where it
    // goes.
    sourcesLabel: "Sources:",
    sources: [
      {
        site: "Tamil Nadu Tourism",
        links: [
          {
            name: "Tamil Nadu Tourism",
            href: "https://tamilnadutourism.tn.gov.in/destinations/salem-district",
          },
        ],
      },
      {
        site: "Wikipedia",
        links: [
          { name: "Salem district", href: "https://en.wikipedia.org/wiki/Salem_district" },
          { name: "Salem", href: "https://en.wikipedia.org/wiki/Salem,_Tamil_Nadu" },
          {
            name: "Economy of Salem",
            href: "https://en.wikipedia.org/wiki/Economy_of_Salem,_Tamil_Nadu",
          },
          { name: "Mettur Dam", href: "https://en.wikipedia.org/wiki/Mettur_Dam" },
          {
            name: "Mettur Thermal Power Station",
            href: "https://en.wikipedia.org/wiki/Mettur_Thermal_Power_Station",
          },
        ],
      },
      {
        site: "Global Energy Monitor",
        links: [
          { name: "Global Energy Monitor", href: "https://www.gem.wiki/Mettur_thermal_station" },
        ],
      },
      {
        site: "Deccan Herald",
        links: [
          {
            name: "Deccan Herald",
            href: "https://www.deccanherald.com/india/tamil-nadu/mettur-dam-opened-for-cultivation-of-short-term-crop-in-cauvery-delta-3583691",
          },
        ],
      },
    ],
    // The small photos, from Wikimedia Commons, each credited as its licence asks (REUSE.toml records the same;
    // docs/decisions/2026-12-07-licensed-photos-from-wikimedia-commons.md).
    photosLabel: "Photos, cropped and resized, from Wikimedia Commons:",
    photos: [
      {
        name: "mangoes",
        href: "https://commons.wikimedia.org/wiki/File:Malgova_mango.jpg",
        by: "",
        licence: "public domain (CC0 1.0)",
        licenceHref: "https://creativecommons.org/publicdomain/zero/1.0/",
      },
      {
        name: "the steel plant's gate",
        href: "https://commons.wikimedia.org/wiki/File:A_photo_of_Salem_Steel_Plant_entrance.JPG",
        by: "Thamizhpparithi Maari",
        licence: "CC BY-SA 3.0",
        licenceHref: "https://creativecommons.org/licenses/by-sa/3.0/",
      },
      {
        name: "cassava",
        href: "https://commons.wikimedia.org/wiki/File:Cassava.jpg",
        by: "Thamizhpparithi Maari",
        licence: "CC BY-SA 3.0",
        licenceHref: "https://creativecommons.org/licenses/by-sa/3.0/",
      },
      {
        name: "Yercaud",
        href: "https://commons.wikimedia.org/wiki/File:Yercaud_view_from_ladys_seat.JPG",
        by: "Tamal Das",
        licence: "CC BY-SA 2.5",
        licenceHref: "https://creativecommons.org/licenses/by-sa/2.5/",
      },
    ],
    treeEyebrow: "Family tree",
    treeHeading: "The ones who came before",
    treeNote: "Only ancestors who have passed away are shown here. Living family stay private.",
    openTree: "Open the full tree",
    privateHeading: "Kept for the family",
    privateNote:
      "The family tree is private, for relatives only. Sign in with your Google account to see it.",
    signIn: "Sign in to see the family tree",
    familySite: "https://family.vergalin.com/family-tree",
    backupText:
      "Vergalin Backup is the family’s private backup tool, used by one family member for the family’s own files.",
    backupLink: "How Vergalin Backup handles your data: the privacy policy",
  },
} as const;
