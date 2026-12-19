# G11 — Digital signing and signature verification

## Section

Part II — II.5 Public and private keys

## Purpose

Show how secret signing credentials authorize a particular spend
while every full node independently checks the authorization
without possessing the secret. Continue the G10 single-key
native SegWit pay-to-witness-public-key-hash (P2WPKH) example.

## Talk track

- “The signer prepares to authorize a particular transaction.
  It uses the private key and a cryptographic digest of the
  transaction data being signed to create a digital signature.
  This is not a picture of a handwritten signature.”
- “The signed transaction includes the transaction details,
  the public key and the signature. The private key is not
  sent to the Bitcoin network. In this example the public key
  and signature are in the input's witness.”
- “How can a full node know that this signature is from the
  appropriate key? It independently retrieves the referenced
  earlier unspent transaction output and checks that the hash
  of the provided public key matches that output's spending
  condition. A signature made using just anyone's private key
  is not sufficient to spend this output.”
- “The node also calculates the appropriate transaction digest
  and verifies the signature using the provided public key.
  It does not need the private key in order to verify the
  signature.”
- “For the usual all-outputs signing mode used in this example,
  changing a payment amount or destination after signing makes
  the original signature fail verification. The altered
  transaction would require new authorization.”
- “Neither the signer nor the miner can exempt a transaction
  from these rules. Each full node independently checks the
  spending authorization, as well as the other consensus rules,
  including the double-spend rules discussed in G07.”

## Diagram reading order

1. The private key and transaction details enter the signing
   operation, on the left.
2. The transaction and its public verification material travel
   to the network; the private key does not.
3. Follow the two distinct authorization checks on the right:
   match the public key to the earlier output's condition,
   then verify the signature against the transaction data.
4. A failing authorization check makes this spend invalid.
   Passing both is necessary, but not sufficient.

## Caveats

- The simple single-key example uses native SegWit P2WPKH
  with an ECDSA signature and SIGHASH_ALL without
  SIGHASH_ANYONECANPAY. The valid witness has the signature
  and public key, and the previous output commits to the
  HASH160 of that key. Different scripts and Taproot
  output types may require different authorization checks.
- Bitcoin signatures commit to data selected by the signature
  hash mode and input type. In this example the signature
  commits to all transaction outputs (including their amounts
  and spending conditions); it does not sign every serialized
  byte of the final transaction. BIP143 defines the digest
  procedure for this witness version. The verifier reconstructs
  that digest from the relevant transaction and previous-output
  data.
- A valid signature demonstrates cryptographic authorization
  under the specified key and rules, not the signer's identity,
  legal title, informed consent or absence of theft. Compromised
  private keys and signing devices can produce valid signatures.
  Verify the intended recipient and amount before signing.
- Other transaction rules still apply, such as the referenced
  output being unspent and input/output value constraints.
  Transaction relay also depends on local policy; successful
  authorization does not guarantee inclusion or confirmation.
- The depiction assumes correct, secure signing; it is not a
  claim that every signing program or device protects its
  secrets. No actual key material or transaction data is shown.

## Technical references

- [Bitcoin Developer Guide: Transactions](https://developer.bitcoin.org/devguide/transactions.html)
- [BIP141: Segregated Witness](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [BIP143: Transaction Signature Verification for Version 0 Witness Program](https://github.com/bitcoin/bips/blob/master/bip-0143.mediawiki)
