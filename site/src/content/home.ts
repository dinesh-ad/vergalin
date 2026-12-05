// The home page's words. The site is in English; Tamil appears only where it is a name, each shown inside lang="ta":
// the five places, with their Tamil Wikipedia spellings, and the Tamil word the name comes from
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
      "Our family's roots are in Mettur taluk, Salem district, Tamil Nadu: the villages around Mecheri, and Mettur, where the Mettur Dam, finished in 1934, holds back the Kaveri as it leaves the hills.",
    // Each place: its English name, its Tamil name and a note.
    places: [
      ["Salem district", "சேலம் மாவட்டம்", "Tamil Nadu"],
      ["Mettur", "மேட்டூர்", "the Mettur Dam on the Kaveri"],
      ["Mecheri", "மேச்சேரி", "Mettur taluk"],
      ["Amaram", "அமரம்", "a village near Mecheri"],
    ],
    damCaption: "The Mettur Dam on the Kaveri.",
    treeEyebrow: "Family tree",
    treeHeading: "The ones who came before",
    treeNote: "Only ancestors who have passed away are shown here. Living family stay private.",
    openTree: "Open the full tree",
    privateHeading: "Kept for the family",
    privateNote:
      "The family tree is private, for relatives only. Sign in with your Google account to see it.",
    signIn: "Sign in to see the family tree",
    backupText:
      "Vergalin Backup is the family’s private backup tool, used by one family member for the family’s own files.",
    backupLink: "How Vergalin Backup handles your data: the privacy policy",
  },
} as const;
