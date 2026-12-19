; Logical02: normal Dali PRG, decompressed in order 2,0,3,1 at $8000.
ENGINE_GROUP_ENTRY     = $e200
ENGINE_GROUP_LIMIT     = $e400
ENGINE_ORIGINAL_CALL   = $1cc7
ENGINE_ORIGINAL_RESUME = $1cca

ENGINE_FINAL_2 = $8000
ENGINE_SIZE_2  = $2000
ENGINE_STAGE_0 = ENGINE_FINAL_2 + ENGINE_SIZE_2
ENGINE_FINAL_0 = $3000
ENGINE_SIZE_0  = $11ff
ENGINE_STAGE_3 = ENGINE_STAGE_0 + ENGINE_SIZE_0
ENGINE_FINAL_3 = $0506
ENGINE_SIZE_3  = $0afa
ENGINE_STAGE_1 = ENGINE_STAGE_3 + ENGINE_SIZE_3
ENGINE_FINAL_1 = $fb00
ENGINE_SIZE_1  = $04fe
ENGINE_STAGE_END = ENGINE_STAGE_1 + ENGINE_SIZE_1

ENGINE_ENERGY_STAGE = ENGINE_STAGE_3 + ($0736 - ENGINE_FINAL_3)
ENGINE_RESTORE_START = $a000
ENGINE_RESTORE_SIZE = ENGINE_STAGE_END - ENGINE_RESTORE_START

.assert ENGINE_STAGE_0 = $a000, error, "Unexpected segment0 staging"
.assert ENGINE_STAGE_3 = $b1ff, error, "Unexpected segment3 staging"
.assert ENGINE_STAGE_1 = $bcf9, error, "Unexpected segment1 staging"
.assert ENGINE_STAGE_END = $c1f7, error, "Unexpected engine group endpoint"
.assert ENGINE_ENERGY_STAGE = $b42f, error, "Energy adapter destination must match group staging"
.assert ENGINE_FINAL_1 + ENGINE_SIZE_1 = $fffe, error, "Copy must preserve live IRQ vector"
.assert ENGINE_STAGE_END <= $d000, error, "Grouped load would cross visible I/O"
