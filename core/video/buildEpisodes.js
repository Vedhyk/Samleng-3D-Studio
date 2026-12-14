// Each row starts on a narrative beat. Pipes mark intentional caption breaks.
const pool = [
  [0, 'The leak', 'Add water.|It vanishes.'],
  [1.7, 'Reveal', 'So why does|THIS stay full?'],
  [3.4, 'Excavation', 'Dig into bare dirt,|but the ground|drinks it dry.'],
  [6.8, 'Foundation', 'Dump gravel.|Problem? Still leaks.'],
  [9.6, 'Reinforcement', '20 tons of water|snap concrete.|Lock in steel.'],
  [12.9, 'Shell', 'Now pour 6 inches|of concrete around it.'],
  [15.9, 'Circulation', 'Only catch?|Still water rots.|Add pipes.'],
  [19.5, 'Waterproofing', 'Concrete still leaks.|Seal with liner|and tile.'],
  [22.4, 'Deck', 'Deck is set.|Wait, one wall|is gone.'],
  [25.1, 'Glass', 'Drop in|thick glass.'],
  [26.8, 'Filling', 'Fill it up.|Watch those|white dots move.'],
  [29.6, 'Filtration', 'Your pump pulls|dirty water down|the orange pipe,|then scrubs it.'],
  [34.3, 'Return', 'Clean water shoots|back through|the blue pipe.'],
  [37.3, 'Replay', 'Congrats, your pool.|Skip one step...']
]
const cabin = [
  [0, 'Reveal', 'Wait, where are|the side walls?'],
  [1.7, 'Footings', 'Drop a cabin|on wet dirt,|and it rots.|Start with 9 piers.'],
  [4.8, 'Brackets', 'Lock them with|steel brackets.'],
  [6.4, 'Beams', '3 heavy beams|carry the weight.'],
  [8.5, 'Joists', 'Problem is,|wide gaps stay open.|Cross them with joists,|then seal the floor.'],
  [12.6, 'Frame', 'Normal walls take time.|The trick?|Build giant triangles|with paired rafters.'],
  [16.7, 'Ridge', 'Pin every peak|with a ridge beam.'],
  [18.8, 'Rear wall', 'Close the back|in solid timber.'],
  [20.6, 'Roof', 'Only catch?|Snow crushes flat roofs.|Drop the roof|to the floor.|Now it IS the walls.'],
  [26.2, 'Interior', 'Inside, 2 beds|tuck under a loft|with a ladder.'],
  [30.3, 'Glazing', 'Too dark inside?|Fill the whole front|with glass.'],
  [33.7, 'Entrance', 'Add a porch|and wide steps.'],
  [36.8, 'Replay', 'Congrats, your A frame.|Hit the lights...']
]

export const buildTypes = ['pool', 'cabin']
const options = {
  pool: [
    ['Why This Glass Pool Never Leaks', 'Add water.|It vanishes.', 'So why does|THIS stay full?'],
    ['How Bare Dirt Becomes a Glass Pool', 'Dig a hole.|Water disappears.', 'What makes|THIS hold?'],
    ['The Secret Inside a Glass Pool', 'A leaking pit,|gone in seconds.', 'How did they|stop it?']
  ],
  cabin: [
    ['Why This Cabin Has No Side Walls', 'Wait, where are|the side walls?', 'Drop a cabin|on wet dirt,|and it rots.|Start with 9 piers.'],
    ['Why Engineers Love Triangle Cabins', 'Why build|a giant triangle?', 'Start on mud,|and wood rots.|Lift it on|9 piers.'],
    ['How a Roof Replaces Both Walls', 'No side walls?|Look closer.', 'First, lift it|off wet ground|with 9 piers.']
  ]
}

// Each independent change still describes the same on-screen action and slot.
const alternate = {
  pool: [
    [2, 'Bare soil drinks|your pool dry|in minutes.'],
    [4, '20 tons of water|crack concrete.|Steel stops it.'],
    [6, 'Trouble is,|dead water turns|swampy fast.|Add a circuit.'],
    [8, '2 chairs set.|One problem:|a wall is gone.'],
    [10, 'As it fills,|track those|white dots.'],
    [13, 'Congrats, it holds.|Skip the liner, though.']
  ],
  cabin: [
    [3, '3 thick beams|span the piers.'],
    [4, 'Still open below.|Cross with joists,|then board it shut.'],
    [5, 'Skip straight walls.|Lock 6 pairs|into triangles.'],
    [8, 'Now drop the roof|all the way down.|Roof becomes wall.'],
    [10, 'Need daylight?|Glass seals the|whole triangle.'],
    [12, 'Congrats, built.|Flip the lights...']
  ]
}

export function buildEpisode(kind, variant = 0, version = 0) {
  if (!Number.isInteger(version) || version < 0 || version > 63 || !buildTypes.includes(kind) || !Number.isInteger(variant) || variant < 0 || variant > 2) {
    throw new Error('Choose an available construction episode.')
  }
  const [title, first, second] = options[kind][variant]
  const rows = kind === 'pool' ? pool : cabin
  const script = { 0: first, 1: second }
  alternate[kind].forEach(([index, line], bit) => {
    if (version & (1 << bit)) script[index] = line
  })
  const beats = rows.map(([start, stage, text], index) => ({
    start, end: rows[index + 1]?.[0] ?? 40, stage,
    cards: (script[index] ?? text).split('|')
  }))
  return { kind, variant, version, title, beats }
}

export function randomBuild(previous, random = Math.random) {
  const choices = buildTypes.flatMap(kind => [0, 1, 2].map(variant => buildEpisode(kind, variant)))
  const available = choices.filter(item => item.kind !== previous?.kind || item.variant !== previous?.variant)
  const picked = available[Math.floor(random() * available.length)]
  return buildEpisode(picked.kind, picked.variant, Math.floor(random() * 64))
}
