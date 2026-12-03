param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,
    [string]$OutputPath = (Join-Path $PSScriptRoot '..\data\aven_logo.ansi'),
    [int]$Width = 48,
    [switch]$IncludeText
)

Add-Type -AssemblyName System.Drawing

$sourcePath = (Resolve-Path -LiteralPath $InputPath).Path
$source = [System.Drawing.Bitmap]::new($sourcePath)
try {
    $minX = $source.Width
    $minY = $source.Height
    $maxX = -1
    $maxY = -1

    for ($y = 0; $y -lt $source.Height; $y++) {
        for ($x = 0; $x -lt $source.Width; $x++) {
            $pixel = $source.GetPixel($x, $y)
            if (($pixel.R + $pixel.G + $pixel.B) -gt 45) {
                $minX = [Math]::Min($minX, $x)
                $minY = [Math]::Min($minY, $y)
                $maxX = [Math]::Max($maxX, $x)
                $maxY = [Math]::Max($maxY, $y)
            }
        }
    }

    if ($maxX -lt 0) {
        throw 'Logo image has no visible pixels.'
    }

    if (-not $IncludeText) {
        # The supplied PNG contains a separate wordmark below the symbol.
        # Keep the first contiguous visible band for the compact terminal mark.
        $iconMaxY = $minY
        for ($y = $minY; $y -lt $source.Height; $y++) {
            $rowVisible = $false
            for ($x = 0; $x -lt $source.Width; $x++) {
                $pixel = $source.GetPixel($x, $y)
                if (($pixel.R + $pixel.G + $pixel.B) -gt 45) {
                    $rowVisible = $true
                    break
                }
            }
            if ($rowVisible) {
                $iconMaxY = $y
            }
            elseif ($y -gt $minY) {
                break
            }
        }
        $maxY = $iconMaxY

        $minX = $source.Width
        $maxX = -1
        for ($y = $minY; $y -le $maxY; $y++) {
            for ($x = 0; $x -lt $source.Width; $x++) {
                $pixel = $source.GetPixel($x, $y)
                if (($pixel.R + $pixel.G + $pixel.B) -gt 45) {
                    $minX = [Math]::Min($minX, $x)
                    $maxX = [Math]::Max($maxX, $x)
                }
            }
        }
    }

    $crop = $source.Clone(
        [System.Drawing.Rectangle]::new($minX, $minY, $maxX - $minX + 1, $maxY - $minY + 1),
        [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
    )
    $pixelHeight = [Math]::Max(2, [Math]::Round($Width * $crop.Height / $crop.Width))
    $resized = [System.Drawing.Bitmap]::new($Width, $pixelHeight)
    try {
        $graphics = [System.Drawing.Graphics]::FromImage($resized)
        try {
            $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::NearestNeighbor
            $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::Half
            $graphics.DrawImage($crop, 0, 0, $Width, $pixelHeight)
        }
        finally {
            $graphics.Dispose()
        }

        $escape = [char]27
        $halfBlock = [char]0x2580
        $lines = [System.Collections.Generic.List[string]]::new()
        for ($y = 0; $y -lt $pixelHeight; $y += 2) {
            $line = ''
            for ($x = 0; $x -lt $Width; $x++) {
                $top = $resized.GetPixel($x, $y)
                $bottom = if ($y + 1 -lt $pixelHeight) {
                    $resized.GetPixel($x, $y + 1)
                }
                else {
                    [System.Drawing.Color]::Black
                }
            $visible = ($top.R + $top.G + $top.B) -gt 45 -or
                ($bottom.R + $bottom.G + $bottom.B) -gt 45
            if ($visible) {
                $line += "$escape[38;2;$($top.R);$($top.G);$($top.B)m$escape[48;2;$($bottom.R);$($bottom.G);$($bottom.B)m$halfBlock"
            }
            else {
                $line += "$escape[48;2;0;0;0m "
            }
            }
            $lines.Add($line + "$escape[0m")
        }

        $parent = Split-Path -Parent $OutputPath
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
        [System.IO.File]::WriteAllText(
            [System.IO.Path]::GetFullPath($OutputPath),
            ($lines -join "`n"),
            [System.Text.UTF8Encoding]::new($false)
        )
    }
    finally {
        $resized.Dispose()
        $crop.Dispose()
    }
}
finally {
    $source.Dispose()
}

Write-Output "Terminal logo written to $OutputPath"
