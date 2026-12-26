// The nine body parts, in the order shown. "pick" is the version Claude chose; versions are the three build methods.
window.VERSIONS = {
  A: { name: 'Picture paint', sub: 'version 1' },
  B: { name: 'Raised relief', sub: 'version 4' },
  C: { name: 'Fresh paint', sub: 'version 2' },
};
window.PARTS = [
  { id: 'chest', name: 'Chest and fur collar', pick: 'A', why: 'The straps, clasp and chain mail are closest to your picture. In raised relief the fur shows the hood folds well, but the chest plate breaks up.' },
  { id: 'shoulders', name: 'Shoulder armor and upper arms', pick: 'C', why: 'The plates read as clean overlapping steel. Picture paint leaves them blotchy.' },
  { id: 'hands', name: 'Forearms and hands', pick: 'A', why: 'The glowing runes are clearest here. Raised relief breaks them into dots.' },
  { id: 'waist', name: 'Belt, skirt and scabbard', pick: 'A', why: 'It has the best wear on the leather, fur and mail.' },
  { id: 'legs', name: 'Thighs', pick: 'A', why: 'The wrapped cloth has the green-brown color of your picture. Fresh paint comes out nearly black.' },
  { id: 'boots', name: 'Shins and boots', pick: 'A', why: 'The leather straps at the back match your picture. Fresh paint is a close second, with cleaner shin plates.' },
  { id: 'cape', name: 'Cape', pick: 'A', why: 'It has the most natural mix of light and dark strands. Raised relief turns it into brickwork.' },
  { id: 'shield', name: 'Shield', pick: 'A', why: 'It is almost exactly your picture, including the plank lines and the studs.' },
  { id: 'sword', name: 'Sword', pick: 'A', why: 'It has the carved guard and the brighter blade.' },
];
