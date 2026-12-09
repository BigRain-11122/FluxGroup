# 站台静帧对标量化：目标 vs 渲染，输出差距表。
param([string]$Render = 'D:\FluxGroup\silicon-earth\engine\Assets\VoxelForge\Baked\neon_station.png')
$ref = 'C:\Users\sjs20\.codely\temp\57c267a5-474f-5c5f-8041-ae0f06b28e9d\image-3.png'
$tools = 'D:\FluxGroup\silicon-earth\engine\Tools'
$report = 'D:\FluxGroup-store\neon-compare.json'
Push-Location $tools
# 直接捕获 stdout 而不是写文件再读，避免文件落盘竞态导致读到旧缓存。
$out = python voxel_quality_benchmark.py $ref $Render
$jsonText = $out -join "`n"
$j = $jsonText | ConvertFrom-Json
"指标              目标     渲染     差距"
"luma_spread       $($j[0].luma_spread)     $($j[1].luma_spread)    (目标>=120)"
"dark_frac         $($j[0].dark_frac)   $($j[1].dark_frac)   (目标0.33)"
"bright_frac       $($j[0].bright_frac)   $($j[1].bright_frac)   (目标0.06)"
"center_vs_side    $($j[0].center_vs_side)   $($j[1].center_vs_side)   (目标72)"
"edge_density      $($j[0].edge_density)   $($j[1].edge_density)   (目标0.27)"
"flat_frac         $($j[0].flat_frac)   $($j[1].flat_frac)   (目标0.31)"
Pop-Location
