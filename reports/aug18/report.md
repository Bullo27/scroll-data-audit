# Vesuvius open-data integrity report

- bucket: `vesuvius-challenge-open-data`
- samples: **39**, volumes audited: **71**
- deep value-check: **no**
- findings: **4** (0 HIGH)
- elapsed: 233.9 s

64 volumes present in the open bucket; 7 catalog volumes not found there.

## Findings

| sev | check | sample | volume | detail |
|-----|-------|--------|--------|--------|
| 🟠 MED | `catalog_shape_missing` | PHerc0343P | `20250521134555-8.640um-1.2m-116keV-masked.zarr` | catalog properties.shape is null/absent but the level-0 array exists with shape [5398, 5057, 5057] |
| 🟠 MED | `catalog_shape_missing` | PHerc0500P2 | `20250528085330-4.317um-1.2m-111keV-masked.zarr` | catalog properties.shape is null/absent but the level-0 array exists with shape [15838, 9423, 9423] |
| 🟠 MED | `catalog_shape_missing` | PHerc0500P2 | `20250526151718-2.215um-0.4m-111keV-masked.zarr` | catalog properties.shape is null/absent but the level-0 array exists with shape [28096, 18209, 18209] |
| 🟠 MED | `catalog_shape_missing` | PHerc0500P2 | `20250820143440-9.362um-1.2m-113keV-masked.zarr` | catalog properties.shape is null/absent but the level-0 array exists with shape [7057, 4196, 4196] |

### Evidence

**MED · catalog_shape_missing · PHerc0343P/20250521134555-8.640um-1.2m-116keV-masked.zarr**  
catalog properties.shape is null/absent but the level-0 array exists with shape [5398, 5057, 5057]  
```json
{
  "catalog_shape": null,
  "array_shape": [
    5398,
    5057,
    5057
  ]
}
```

**MED · catalog_shape_missing · PHerc0500P2/20250528085330-4.317um-1.2m-111keV-masked.zarr**  
catalog properties.shape is null/absent but the level-0 array exists with shape [15838, 9423, 9423]  
```json
{
  "catalog_shape": null,
  "array_shape": [
    15838,
    9423,
    9423
  ]
}
```

**MED · catalog_shape_missing · PHerc0500P2/20250526151718-2.215um-0.4m-111keV-masked.zarr**  
catalog properties.shape is null/absent but the level-0 array exists with shape [28096, 18209, 18209]  
```json
{
  "catalog_shape": null,
  "array_shape": [
    28096,
    18209,
    18209
  ]
}
```

**MED · catalog_shape_missing · PHerc0500P2/20250820143440-9.362um-1.2m-113keV-masked.zarr**  
catalog properties.shape is null/absent but the level-0 array exists with shape [7057, 4196, 4196]  
```json
{
  "catalog_shape": null,
  "array_shape": [
    7057,
    4196,
    4196
  ]
}
```

## Per-volume coverage

| sample | volume | in bucket | levels | L0 shape | dtype | findings |
|--------|--------|-----------|--------|----------|-------|----------|
| PHerc0800 | `20250521135224-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [24298, 9867, 9867] | |u1 | 0 |
| PHerc0846B | `20250804142305-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [13926, 7859, 7859] | |u1 | 0 |
| PHerc0268 | `20251110183117-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [14833, 12145, 12145] | |u1 | 0 |
| PHerc0257 | `20250821151750-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [18872, 8388, 8388] | |u1 | 0 |
| PHerc0483B | `20251124083638-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [11880, 8343, 8343] | |u1 | 0 |
| PHerc0175A | `20250521115057-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [12748, 9363, 9363] | |u1 | 0 |
| PHerc0191 | `20250821151635-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [18977, 8387, 8387] | |u1 | 0 |
| PHercMANB | `20260323091048-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [72681, 26723, 26723] | |u1 | 0 |
| PHercParis3 | `20260427095331-2.400um-0.2m-78keV-masked.zarr` | ✓ | 6 | [68417, 42403, 42403] | |u1 | 0 |
| PHerc0490B | `20250521151215-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [10648, 8343, 8343] | |u1 | 0 |
| PHerc1667 | `20251217075048-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [37076, 15229, 15229] | |u1 | 0 |
| PHerc1667 | `20260323082859-1.129um-0.2m-59keV-masked.zarr` | ✓ | 6 | [42209, 22122, 20276] | |u1 | 0 |
| PHerc1667 | `20231117161658-7.910um-53keV-masked.zarr` | — | 0 |  |  | 0 |
| PHerc1667 | `20231107190228-3.240um-88keV-masked.zarr` | — | 0 |  |  | 0 |
| PHerc0343P | `20260304131111-2.215um-0.4m-111keV-masked.zarr` | ✓ | 6 | [20714, 13155, 13155] | |u1 | 0 |
| PHerc0343P | `20250521134555-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [5398, 5057, 5057] | |u1 | 1 |
| PHercParis4 | `20230205180739-7.910um-54keV-masked.zarr` | — | 0 |  |  | 0 |
| PHercParis4 | `20230206171837-7.910um-54keV-masked.zarr` | — | 0 |  |  | 0 |
| PHercParis4 | `20260608103018-1.129um-0.2m-78keV-masked.zarr` | ✓ | 6 | [59969, 36006, 32354] | |u1 | 0 |
| PHercParis4 | `20260323153942-2.400um-0.2m-137keV-masked.zarr` | ✓ | 6 | [6625, 8431, 8431] | |u1 | 0 |
| PHercParis4 | `20260310170716-45.532um-11.0m-74keV-masked.zarr` | ✓ | 6 | [4071, 2264, 2264] | |u1 | 0 |
| PHercParis4 | `20260310173927-45.532um-11.0m-110keV-masked.zarr` | ✓ | 6 | [4066, 2264, 2264] | |u1 | 0 |
| PHercParis4 | `20260411134726-2.400um-0.2m-78keV-masked.zarr` | ✓ | 6 | [75784, 32693, 32693] | |u1 | 0 |
| PHerc1451 | `20260319101107-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [59944, 20811, 20811] | |u1 | 0 |
| PHerc1451 | `20250521151225-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [17998, 5815, 5815] | |u1 | 0 |
| PHerc0500P2 | `20250528085330-4.317um-1.2m-111keV-masked.zarr` | ✓ | 6 | [15838, 9423, 9423] | |u1 | 1 |
| PHerc0500P2 | `20250526151718-2.215um-0.4m-111keV-masked.zarr` | ✓ | 6 | [28096, 18209, 18209] | |u1 | 1 |
| PHerc0500P2 | `20250820143440-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [7057, 4196, 4196] | |u1 | 1 |
| PHerc0500P2 | `20250821110041-0.550um-0.1m-65keV-masked.zarr` | ✓ | 6 | [12320, 10813, 3891] | |u1 | 0 |
| PHerc0490A | `20250521151210-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [11698, 9101, 9101] | |u1 | 0 |
| PHerc0332 | `20231027191953-3.240um-53keV-masked.zarr` | — | 0 |  |  | 0 |
| PHerc0332 | `20251211183505-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [33592, 15761, 15761] | |u1 | 0 |
| PHerc0332 | `20231117143551-7.910um-53keV-masked.zarr` | — | 0 |  |  | 0 |
| PHerc0332 | `20231201141544-3.240um-70keV-masked.zarr` | — | 0 |  |  | 0 |
| PHerc0814 | `20260521123630-1.129um-0.2m-59keV-masked.zarr` | ✓ | 6 | [46721, 22078, 20284] | |u1 | 0 |
| PHerc0814 | `20250804134230-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [19390, 5784, 5784] | |u1 | 0 |
| PHerc0814 | `20260309142202-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [74568, 23891, 23891] | |u1 | 0 |
| PHerc1545 | `20250821151648-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [20961, 7506, 7506] | |u1 | 0 |
| PHerc0175B | `20250521125822-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [15897, 9613, 9613] | |u1 | 0 |
| PHercMANBp | `20251216152116-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [17148, 12577, 12577] | |u1 | 0 |
| PHercMANBp | `20260427100434-1.129um-0.2m-59keV-masked.zarr` | ✓ | 6 | [35024, 22137, 20286] | |u1 | 0 |
| PHerc0826 | `20250821151701-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [16920, 8169, 8169] | |u1 | 0 |
| PHerc1218 | `20250521120456-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [23247, 7593, 7593] | |u1 | 0 |
| PHerc1299 | `20260309130042-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [49233, 20579, 20579] | |u1 | 0 |
| PHerc0125 | `20250821151825-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [20840, 8387, 8387] | |u1 | 0 |
| PHerc0841 | `20250821151531-9.366um-1.2m-113keV-masked.zarr` | ✓ | 6 | [19400, 7703, 7703] | |u1 | 0 |
| PHerc0841 | `20260319124803-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [15121, 30469, 30469] | |u1 | 0 |
| PHerc1203 | `20260319130212-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [15137, 26493, 26493] | |u1 | 0 |
| PHerc1203 | `20250820131727-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [18977, 6844, 6844] | |u1 | 0 |
| PHerc0846A | `20260319102732-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [15137, 29587, 29587] | |u1 | 0 |
| PHerc0846A | `20250728152254-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [14019, 7726, 7726] | |u1 | 0 |
| PHercMAN5 | `20260311104824-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [31640, 17495, 17495] | |u1 | 0 |
| PHerc0343 | `20250521140437-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [17998, 8595, 8595] | |u1 | 0 |
| PHerc0009B | `20260319104112-2.401um-0.3m-77keV-masked.zarr` | ✓ | 6 | [29112, 28259, 28259] | |u1 | 0 |
| PHerc0009B | `20250521125136-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [9598, 7837, 7837] | |u1 | 0 |
| PHerc0009B | `20250820154339-2.401um-0.3m-77keV-masked.zarr` | ✓ | 6 | [29112, 28259, 28259] | |u1 | 0 |
| PHerc0813 | `20250821151723-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [16993, 7947, 7947] | |u1 | 0 |
| PHerc1447 | `20250521151220-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [24297, 8343, 8343] | |u1 | 0 |
| PHerc0358 | `20250821151737-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [14744, 7783, 7783] | |u1 | 0 |
| PHerc0306B | `20250521133212-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [15898, 8849, 8849] | |u1 | 0 |
| PHerc0139 | `20260413113053-1.129um-0.2m-59keV-masked.zarr` | ✓ | 6 | [19297, 35971, 32318] | |u1 | 0 |
| PHerc0139 | `20260319133050-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [15137, 26061, 26061] | |u1 | 0 |
| PHerc0139 | `20260319133554-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [19368, 26105, 26105] | |u1 | 0 |
| PHerc0139 | `20260102150214-2.399um-0.2m-78keV-masked.zarr` | ✓ | 6 | [76953, 26511, 26511] | |u1 | 0 |
| PHerc0139 | `20250820105138-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [19393, 26105, 26105] | |u1 | 0 |
| PHerc0139 | `20250728140407-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [20974, 6621, 6621] | |u1 | 0 |
| PHerc0139 | `20250822062710-2.403um-0.2m-77keV-masked.zarr` | ✓ | 6 | [15137, 26061, 26061] | |u1 | 0 |
| PHerc0211 | `20250821151803-9.362um-1.2m-113keV-masked.zarr` | ✓ | 6 | [19416, 7948, 7948] | |u1 | 0 |
| PHerc0172 | `20241024131839-7.910um-53keV-masked.zarr` | ✓ | 6 | [20820, 6700, 9100] | |u1 | 0 |
| PHerc0172 | `20241024131838-7.910um-53keV-masked.zarr` | ✓ | 6 | [21000, 6700, 9100] | |u1 | 0 |
| PHerc0483A | `20250521140913-8.640um-1.2m-116keV-masked.zarr` | ✓ | 6 | [15898, 8849, 8849] | |u1 | 0 |
