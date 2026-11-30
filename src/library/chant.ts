// Recorded chanting of a passage, streamed from the site that publishes it: the library links to the audio and keeps
// no copy. Sri Aurobindo's Ṛgveda site has two recitations of every hymn, one MP3 a hymn, numbered as this edition is
// (the Vālakhilya inline at VIII.49–59, 1,028 hymns).

export type Recording = { id: string; label: string; credit: string; src: string };
export type Chant = { recordings: Recording[]; page: string; site: string };

const AUROBINDO = 'https://sri-aurobindo.co.in/workings/matherials/rigveda';

/** The chant for a block of the Ṛgveda (or one of its translations, which share its hymn numbers), if there is one. */
export function chantFor(textId: string, translationOf: string | undefined, block: string): Chant | null {
  if (textId !== 'rigveda' && translationOf !== 'rigveda') return null;
  const m = /^(\d+)\.(\d+)$/.exec(block);
  if (!m) return null;
  const md = m[1].padStart(2, '0');
  const file = `${AUROBINDO}/${md}/${md}-${m[2].padStart(3, '0')}`;
  return {
    page: `${file}.htm`,
    site: 'Sri Aurobindo’s Ṛgveda site',
    recordings: [
      {
        id: 'sharma-bhatta',
        label: 'Sharma & Bhatta',
        credit: 'Sri Shyama Sundara Sharma and Sri Satya Krishna Bhatta, recorded by Sriranga Digital Software Technologies (2012)',
        src: `${file}_2.mp3`,
      },
      { id: 'south-indian', label: 'South Indian brahmins', credit: 'South Indian brahmins (reciters not named)', src: `${file}.mp3` },
    ],
  };
}
