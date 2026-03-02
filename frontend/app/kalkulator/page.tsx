"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";

export default function KalkulatorPage() {
  const [origSts, setOrigSts] = useState("");
  const [origGauge, setOrigGauge] = useState("");
  const [myGauge, setMyGauge] = useState("");
  const [origRows] = useState("0");
  const [origRowGauge, setOrigRowGauge] = useState("");
  const [myRowGauge, setMyRowGauge] = useState("");
  const [targetWidth, setTargetWidth] = useState("");
  const [targetLength, setTargetLength] = useState("");
  const [proportional, setProportional] = useState(false);

  const [result, setResult] = useState<{
    new_stitches: number;
    new_rows: number;
    target_width_cm: number;
    target_length_cm: number;
  } | null>(null);

  const [loading, setLoading] = useState(false);

  async function calculate() {
    setLoading(true);
    try {
      const r = await api.calculator.adapt({
        orig_stitches: parseInt(origSts),
        orig_gauge: parseFloat(origGauge),
        my_gauge: parseFloat(myGauge),
        orig_rows: parseInt(origRows) || 0,
        orig_row_gauge: parseFloat(origRowGauge),
        my_row_gauge: parseFloat(myRowGauge),
        target_width_cm: parseFloat(targetWidth),
        target_length_cm: parseFloat(targetLength),
        use_proportional: proportional,
      });
      setResult(r);
    } catch {
      alert("Błąd obliczenia – sprawdź połączenie z backendem");
    } finally {
      setLoading(false);
    }
  }

  const canCalculate =
    origSts && origGauge && myGauge && myRowGauge && targetLength;

  return (
    <div className="space-y-6 max-w-xl">
      <h1 className="text-2xl font-bold">Kalkulator</h1>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Parametry przeliczenia</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-4">
          <div>
            <Label>Oczka wzoru (cast-on)</Label>
            <Input type="number" value={origSts} onChange={(e) => setOrigSts(e.target.value)} />
          </div>
          <div>
            <Label>Próbka wzoru – oczka/10 cm</Label>
            <Input type="number" value={origGauge} onChange={(e) => setOrigGauge(e.target.value)} />
          </div>
          <div>
            <Label>Moja próbka – oczka/10 cm</Label>
            <Input type="number" value={myGauge} onChange={(e) => setMyGauge(e.target.value)} />
          </div>
          <div>
            <Label>Próbka wzoru – rzędy/10 cm</Label>
            <Input type="number" value={origRowGauge} onChange={(e) => setOrigRowGauge(e.target.value)} />
          </div>
          <div>
            <Label>Moja próbka – rzędy/10 cm</Label>
            <Input type="number" value={myRowGauge} onChange={(e) => setMyRowGauge(e.target.value)} />
          </div>
          <div>
            <Label>Docelowa szerokość (cm)</Label>
            <Input type="number" value={targetWidth} onChange={(e) => setTargetWidth(e.target.value)} />
          </div>
          <div>
            <Label>Docelowa długość (cm)</Label>
            <Input type="number" value={targetLength} onChange={(e) => setTargetLength(e.target.value)} />
          </div>
          <div className="col-span-2 flex items-center gap-2">
            <input
              type="checkbox"
              id="proportional"
              checked={proportional}
              onChange={(e) => setProportional(e.target.checked)}
              className="h-4 w-4"
            />
            <Label htmlFor="proportional">
              Proporcjonalne skalowanie (dla wzorów z kablami)
            </Label>
          </div>
          <div className="col-span-2">
            <Button onClick={calculate} disabled={!canCalculate || loading} className="w-full">
              {loading ? "Obliczam..." : "Oblicz"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Wyniki</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-3 text-sm">
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-muted-foreground">Nowe oczka</span>
              <Badge className="text-base">{result.new_stitches}</Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-muted-foreground">Nowe rzędy</span>
              <Badge className="text-base">{result.new_rows}</Badge>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-muted-foreground">Szerokość</span>
              <span className="font-semibold">{result.target_width_cm} cm</span>
            </div>
            <div className="flex items-center justify-between rounded-lg border p-3">
              <span className="text-muted-foreground">Długość</span>
              <span className="font-semibold">{result.target_length_cm} cm</span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
