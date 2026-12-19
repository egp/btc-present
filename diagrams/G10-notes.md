# G10 — Private keys, public keys and Bitcoin addresses

## Section

Part II — II.5 Public and private keys

## Purpose

Distinguish the secret authorization credential, its public
verification key and a receiving address. Illustrate derivation
for one common single-key Bitcoin address type.

## Talk track

- “A private key is a secret number in a permitted range. A wallet
  or signing device uses securely generated secret material to
  create or derive private keys. A private key is not a resettable
  website password.”
- “Elliptic-curve mathematics derives the corresponding public
  key from the private key. Creating the public key is easy for
  someone with the private key. Recovering that private key from the
  public key is computationally infeasible with known classical
  methods, assuming sound cryptography and secure key generation.”
- “The private key is used to make a digital signature; the public
  key is used to verify it. Correct signing does not require
  disclosing the private key.”
- “A receiving address is not the same thing as the public key.
  For this native SegWit pay-to-witness-public-key-hash example
  (P2WPKH), hash the public key and encode the witness program in
  the checksummed Bech32 address format.”
- “The payer uses the address to construct an output with the
  corresponding spending condition. Bitcoin remains represented
  by transaction outputs in the ledger; the address is not an
  account containing coins.”
- “Share the intended receiving address when receiving a payment.
  Never share the private key or recovery words. Public information
  alone does not give the ability to create the required signature.”

## Diagram reading order

1. Start with the private key and its secret status.
2. Follow the forward derivation to the public verification key.
3. Follow the hash and encoding step to the example receiving address.
4. Emphasize the computationally one-way relationship and distinct
   roles of signing, verification and receiving.

## Caveats

- This diagram is specifically a single-key native SegWit key-hash
  example. Other address types may encode script hashes, different
  witness programs or an output public key; addresses are not
  universally hashes of a single public key.
- In the depicted P2WPKH case, the witness program is the 20-byte
  HASH160 (RIPEMD-160 of SHA-256) of the serialized public key.
  Bech32 encoding adds a network prefix, witness version and
  checksum. Encoding itself is reversible; it is not encryption.
- Bitcoin private keys are scalars in the secp256k1 group range,
  not arbitrary passwords; wallets may derive multiple keys from
  a single backup. Recovery words can protect or reconstruct
  signing credentials and must be kept secret.
- The public key and address are not signing secrets, but sharing
  or reusing public information can reduce privacy. An address
  should be checked against the intended recipient and network.
- The computational claim assumes current classical cryptographic
  security, not mathematical impossibility or protection against
  every future technology or compromised device.
- No actual keys, recovery material, addresses or transaction
  identifiers are included in the illustration.

## Technical references

- [Bitcoin Developer Guide: Wallets](https://developer.bitcoin.org/devguide/wallets.html)
- [BIP141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [BIP173: Bech32 addresses](https://github.com/bitcoin/bips/blob/master/bip-0173.mediawiki)
- [BIP350: Bech32m addresses](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki)
