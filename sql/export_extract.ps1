# export_extract.ps1 - writes dbo.source_extract_v1 to data\staging\source_extract.csv
# Run in Windows PowerShell:   powershell -ExecutionPolicy Bypass -File C:\project\sql\export_extract.ps1
# Adjust $server if your instance name differs (SSMS shows it in Object Explorer).
$server = '.\SQLEXPRESS'
$out    = 'C:\project\data\staging\source_extract.csv'
$cs     = "Server=$server;Database=PdM;Integrated Security=True;TrustServerCertificate=True"
$inv    = [System.Globalization.CultureInfo]::InvariantCulture

New-Item -ItemType Directory -Force -Path (Split-Path $out) | Out-Null
$conn = New-Object System.Data.SqlClient.SqlConnection $cs
$conn.Open()
$cmd = $conn.CreateCommand()
$cmd.CommandText = 'SELECT * FROM dbo.source_extract_v1 ORDER BY machineID, prediction_time'
$cmd.CommandTimeout = 0
$r  = $cmd.ExecuteReader()
$sw = New-Object System.IO.StreamWriter($out, $false, (New-Object System.Text.UTF8Encoding($false)))

$sw.WriteLine((0..($r.FieldCount - 1) | ForEach-Object { $r.GetName($_) }) -join ',')
$n = 0
while ($r.Read()) {
    $vals = for ($i = 0; $i -lt $r.FieldCount; $i++) {
        if ($r.IsDBNull($i)) { '' }
        else {
            $v = $r.GetValue($i)
            if     ($v -is [datetime]) { $v.ToString('yyyy-MM-dd HH:mm:ss', $inv) }
            elseif ($v -is [double])   { $v.ToString('R', $inv) }
            else                       { [string]::Format($inv, '{0}', $v) }
        }
    }
    $sw.WriteLine($vals -join ',')
    $n++
}
$sw.Close(); $r.Close(); $conn.Close()

"Rows written: $n  ->  $out"
Get-FileHash $out -Algorithm SHA256 | Select-Object Hash, Path
