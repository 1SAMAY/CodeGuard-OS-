param(
    [string]$OutputPath = ".\desktop\assets\icon.ico"
)

$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Drawing

function New-IconImageBytes {
    param([int]$Size)

    $bitmap = New-Object System.Drawing.Bitmap $Size, $Size
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.Clear([System.Drawing.Color]::Transparent)

    $scale = $Size / 256.0
    function S([float]$Value) { return [int][Math]::Round($Value * $scale) }

    $bgBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 16, 37, 26))
    $shieldBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 31, 122, 70))
    $innerBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 247, 247, 244))
    $mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 138, 163, 142))
    $checkPen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 31, 122, 70)), (S 18)
    $checkPen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $checkPen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $checkPen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round

    $rect = New-Object System.Drawing.Rectangle (S 0), (S 0), (S 256), (S 256)
    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $radius = S 52
    $diameter = $radius * 2
    $path.AddArc($rect.X, $rect.Y, $diameter, $diameter, 180, 90)
    $path.AddArc($rect.Right - $diameter, $rect.Y, $diameter, $diameter, 270, 90)
    $path.AddArc($rect.Right - $diameter, $rect.Bottom - $diameter, $diameter, $diameter, 0, 90)
    $path.AddArc($rect.X, $rect.Bottom - $diameter, $diameter, $diameter, 90, 90)
    $path.CloseFigure()
    $graphics.FillPath($bgBrush, $path)

    $shield = New-Object System.Drawing.Drawing2D.GraphicsPath
    [void]$shield.AddPolygon(@(
        (New-Object System.Drawing.Point (S 128), (S 34)),
        (New-Object System.Drawing.Point (S 202), (S 62)),
        (New-Object System.Drawing.Point (S 202), (S 117)),
        (New-Object System.Drawing.Point (S 190), (S 159)),
        (New-Object System.Drawing.Point (S 165), (S 195)),
        (New-Object System.Drawing.Point (S 128), (S 222)),
        (New-Object System.Drawing.Point (S 91), (S 195)),
        (New-Object System.Drawing.Point (S 66), (S 159)),
        (New-Object System.Drawing.Point (S 54), (S 117)),
        (New-Object System.Drawing.Point (S 54), (S 62))
    ))
    $graphics.FillPath($shieldBrush, $shield)

    $inner = New-Object System.Drawing.Drawing2D.GraphicsPath
    [void]$inner.AddPolygon(@(
        (New-Object System.Drawing.Point (S 128), (S 52)),
        (New-Object System.Drawing.Point (S 184), (S 73)),
        (New-Object System.Drawing.Point (S 184), (S 116)),
        (New-Object System.Drawing.Point (S 174), (S 148)),
        (New-Object System.Drawing.Point (S 154), (S 178)),
        (New-Object System.Drawing.Point (S 128), (S 198)),
        (New-Object System.Drawing.Point (S 102), (S 178)),
        (New-Object System.Drawing.Point (S 82), (S 148)),
        (New-Object System.Drawing.Point (S 72), (S 116)),
        (New-Object System.Drawing.Point (S 72), (S 73))
    ))
    $graphics.FillPath($innerBrush, $inner)
    $graphics.DrawLines($checkPen, @(
        (New-Object System.Drawing.Point (S 90), (S 115)),
        (New-Object System.Drawing.Point (S 111), (S 136)),
        (New-Object System.Drawing.Point (S 166), (S 81))
    ))
    $graphics.FillRectangle($mutedBrush, (S 85), (S 186), (S 86), (S 12))

    $stream = New-Object System.IO.MemoryStream
    $writer = New-Object System.IO.BinaryWriter $stream
    $xorRowBytes = [int]([Math]::Floor((($Size * 24) + 31) / 32) * 4)
    $maskRowBytes = [int]([Math]::Floor(($Size + 31) / 32) * 4)
    $imageBytes = ($xorRowBytes * $Size) + ($maskRowBytes * $Size)

    $writer.Write([UInt32]40)
    $writer.Write([Int32]$Size)
    $writer.Write([Int32]($Size * 2))
    $writer.Write([UInt16]1)
    $writer.Write([UInt16]24)
    $writer.Write([UInt32]0)
    $writer.Write([UInt32]$imageBytes)
    $writer.Write([Int32]0)
    $writer.Write([Int32]0)
    $writer.Write([UInt32]0)
    $writer.Write([UInt32]0)

    for ($y = $Size - 1; $y -ge 0; $y--) {
        $rowStart = $stream.Position
        for ($x = 0; $x -lt $Size; $x++) {
            $color = $bitmap.GetPixel($x, $y)
            $writer.Write([byte]$color.B)
            $writer.Write([byte]$color.G)
            $writer.Write([byte]$color.R)
        }

        $rowBytes = [int]($stream.Position - $rowStart)
        for ($padding = $rowBytes; $padding -lt $xorRowBytes; $padding++) {
            $writer.Write([byte]0)
        }
    }

    $mask = New-Object byte[] ($maskRowBytes * $Size)
    $writer.Write($mask)
    $writer.Flush()

    $graphics.Dispose()
    $bitmap.Dispose()
    return ,$stream.ToArray()
}

$root = Split-Path -Parent $PSScriptRoot
$resolvedOutput = if ([System.IO.Path]::IsPathRooted($OutputPath)) {
    $OutputPath
} else {
    Join-Path $root $OutputPath
}

$outputDir = Split-Path -Parent $resolvedOutput
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

$images = @(16, 32, 48) | ForEach-Object {
    [pscustomobject]@{
        Size = $_
        Bytes = [byte[]](New-IconImageBytes -Size $_)
    }
}

$fileStream = [System.IO.File]::Create($resolvedOutput)
$writer = New-Object System.IO.BinaryWriter $fileStream
try {
    $writer.Write([UInt16]0)
    $writer.Write([UInt16]1)
    $writer.Write([UInt16]$images.Count)

    $offset = 6 + (16 * $images.Count)
    foreach ($image in $images) {
        $sizeByte = if ($image.Size -eq 256) { 0 } else { $image.Size }
        $writer.Write([byte]$sizeByte)
        $writer.Write([byte]$sizeByte)
        $writer.Write([byte]0)
        $writer.Write([byte]0)
        $writer.Write([UInt16]1)
        $writer.Write([UInt16]24)
        $writer.Write([UInt32]$image.Bytes.Length)
        $writer.Write([UInt32]$offset)
        $offset += $image.Bytes.Length
    }

    foreach ($image in $images) {
        $writer.Write([byte[]]$image.Bytes)
    }
}
finally {
    $writer.Dispose()
    $fileStream.Dispose()
}

Write-Host "Generated icon: $resolvedOutput"
