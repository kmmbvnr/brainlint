# RuAdapt encyclopedia rights and paragraph alignment

**Defer the paired Russian article experiment.** The B→A release is publicly readable and the originating institute describes classroom use. We found no source-specific grant covering republication of the paragraph texts, inclusion in MIT-licensed fixtures, or submission to an external extraction service. The paragraph CSV also lacks article identifiers. Even with permission, treating adjacent rows as a reconstructed article would give a reader an unverified history.

## What the source establishes

The encyclopedia subset derives from the Pushkin State Russian Language Institute's multimedia cultural dictionary. Its maintainers describe A, B and C proficiency variants, CATS alignment, and the omission of identical B and C article versions. For the B→A paragraph release they report 58 texts and 508 pairs; parsing the pinned CSV yielded exactly 508 data records. The four fields are source paragraph, cosine similarity, target paragraph and level. They carry no article key, source URL or in-article offsets. [Subset documentation](https://github.com/Digital-Pushkin-Lab/RuAdapt/blob/e124ea78ffae7ba105c4f48c2a21c6f8e5f80dd6/Encyclopedic/readme.md) · [Audited file](https://github.com/Digital-Pushkin-Lab/RuAdapt/blob/e124ea78ffae7ba105c4f48c2a21c6f8e5f80dd6/Encyclopedic/lsslovar_B_to_A_par.csv)

The repository README and encyclopedia-specific README identify the source and offer access. The pinned tree has no license file and GitHub's repository license endpoint returned 404. The dictionary description identifies its educational audience. It supplies no text-republication grant that we could verify. Its machine-readable rights endpoint returned HTTP 403, so that endpoint supplies no evidence either way. A license on an aligner, model, article about the dataset or separate subcorpus would apply to a different work. [Pinned release](https://github.com/Digital-Pushkin-Lab/RuAdapt/tree/e124ea78ffae7ba105c4f48c2a21c6f8e5f80dd6) · [Dictionary description](https://ls.pushkininstitute.ru/lsslovar/?title=Лингвострановедческий_словарь_«Россия»:Описание)

For this audit we inspected public pairs in memory and report our own classifications, row identifiers, counts and paraphrased reasons. No corpus text, derived text fixture or model response was added. A broader local computational study, provider processing and public redistribution require separate confirmation of which uses are covered. We have no permission letter or executed agreement. The evidence supports publishing this audit and pointers to the public original; it does not settle all uses that might be permissible under applicable law.

## Sample and judgments

Number the CSV **data records** from 1 after parsing quoted fields and embedded newlines. Order all 508 by the SHA-256 digest of the UTF-8 string `brainlint66/` followed by the decimal record number. Inspect the first 20 complete pairs, then display them below in numeric order. Selection and categories were fixed before reading the sample. One Russian-reading research agent compared the principal assertions, referents and omitted or added material. There was no independent second rating. [Sampling decision](https://github.com/kmmbvnr/brainlint/issues/66#issuecomment-7413528483)

| Row | Judgment | Basis |
|---:|---|---|
| 36 | Partial | Same theatre, building date and earlier name. The company’s foundation and later names disappear. |
| 47 | Partial | Founding and the collection survive. The later library naming history disappears. |
| 53 | Match | Same claim about worshippers gathering on major feast days, with a shorter list. |
| 79 | Partial | The brothers' publishing venture overlaps, but the books and their themes disappear; the return to the city is added. |
| 90 | Match | Identical artist attribution. This is a caption and offers no reading-level contrast. |
| 187 | Partial | Political writing and removal from the capital survive a much longer literary biography. |
| 214 | **Mismatch** | The source explains historical civil registration and its later change. The target is a wedding-rite list fragment. The marriage vocabulary overlaps, but the assertions differ. |
| 248 | Match | Both define the same religious holiday by the event it commemorates. |
| 252 | Match | Both identify the character's residence and the children's letters. The target adds historical dating. |
| 287 | Partial | A citywide inventory of landmarks becomes a list of just its theatres. |
| 288 | Match | The performing ensemble stays the same; the reference to arranging the song is compressed. |
| 336 | Partial | Theatre popularity and scarce tickets survive. The description of its audience changes to a prominent performer. |
| 347 | Partial | The child's authorship of the refrain survives. The date and the wider peace theme disappear. |
| 348 | Partial | The final romantic refusal survives, while the earlier plot and its causes disappear. |
| 359 | Partial | Both discuss the winter hat across social groups. One explains ear flaps, the other adds fur as a marker of status. |
| 389 | Partial | Both enumerate venues for children's celebrations. The claim about the national event disappears. |
| 417 | Partial | Both describe the protagonist being baked. Only the longer passage covers the escape and encounters. |
| 423 | Partial | Both credit the theatre's successful Chekhov productions. The meeting with its founders and particular later plays disappear. |
| 437 | Partial | The children's magazine survives. Restaurant and café naming practices disappear. |
| 481 | Partial | The actors are the same. The separate claim about artistic leadership disappears. |

**One strict mismatch in 20 inspected rows (5%).** Five pairs preserved the main assertion, including the identical caption, and 14 retained a shared proposition but materially changed coverage. Thus 19/20 had some semantic correspondence, while only 4/20 were nonidentical close matches under this rubric. This is a row sample from one level combination. Neither the 58 article identities nor the rate of article-level alignment error can be inferred from it. The cosine field was visible and the judgments are qualitative.

For a replication, obtain the rights holder's scope for local processing, any provider transmission and distribution of recordings separately. Obtain entry IDs, order and boundaries for both versions. Then audit whether each paired entry preserves enough propositions to interpret differences in warnings. Without those two inputs, a local paragraph-level description can address alignment quality but cannot reproduce the OneStopEnglish article-level bootstrap or memory-window experiment.
