# The Falcon's Ridge

@characters: Tran, Rongtai, Darius
@location: Falcon Ridge Temple
@tags: mystery, ancient artifact, adventure
@summary: A search for the hidden falcon seal that unlocks an ancient vault.

## Chapter 1: The Arrival

The ancient stone steps wound their way up the mountainside, disappearing into the mist above. Tran's muscles ached from the climb, but the pendant around his neck seemed to grow warmer with each step. This had to be the place.

As he reached the plateau, a figure emerged from the temple doorway. An elderly man with a long white beard stood silently, watching.

"You've come a long way," the old man said finally. "Few find this path anymore."

Tran bowed slightly. "I seek the guardian of the temple."

"I am Rongtai," the old man replied. "And I have been waiting for you."

@flag: temple_reached=true

## Chapter 2: The Hidden Chamber

The temple interior was lit by flickering butter lamps that cast long shadows across ornate carvings. Rongtai led Tran through a series of corridors, each turn seeming to defy the dimensions of the structure visible from outside.

"There isn't much time," Rongtai said. "The falcon seal must be found before they arrive."

"Who?" Tran asked, but received no answer.

Finally, they reached a small chamber with a circular stone table at its center. Strange markings covered its surface.

"These markings," Tran said, examining them closely. "They match the description in the old manuscript."

"You recognize them?" Rongtai asked, his eyebrows raised.

"My master studied them for years. He believed they led to something powerful."

"They're instructions to unlock the vault," Rongtai explained. "But we need the seal."

@state: vault: locked

Tran felt uneasy. "Why trust me with this?"

"The pendant you wear," Rongtai said, gesturing to Tran's necklace. "Only the chosen carry that symbol."

@decision: trust_rongtai: completely, partially, not at all

## Chapter 3: The Arrival of Darius

A sudden commotion echoed from the temple entrance. Heavy footsteps and voices disturbed the silence.

"They're here," Rongtai whispered, his face grim. "We must hurry."

A tall man with a scar across his cheek entered the chamber, flanked by two armed guards. His eyes narrowed when he saw Tran.

"So," the man said, "another seeker arrives before me." He turned to Rongtai. "Your games grow tiresome, old man."

"Darius," Rongtai acknowledged coldly. "The temple is not a place for weapons."

Darius smiled without warmth. "The temple is not a place for secrets either, yet here we are."

"The seal belongs to its rightful guardian," Rongtai insisted.

"And who might that be?" Darius asked, his gaze shifting between Tran and Rongtai. "You? Or perhaps your new apprentice?"

Tran stepped forward. "I am no one's apprentice. I seek the seal for my own purpose."

"At least he's honest," Darius said with a laugh. "Unlike you, Rongtai."

@flag: darius_encountered=true

Tension filled the air as the three stood around the stone table, each with their own agenda, united only by their search for the falcon seal.

@state: tension: high
