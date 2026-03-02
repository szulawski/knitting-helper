"use client";
import { useEffect, useState } from "react";
import { api, Yarn } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { toast } from "sonner";
import { Plus } from "lucide-react";

export default function KatalogPage() {
  const [yarns, setYarns] = useState<Yarn[]>([]);
  const [addOpen, setAddOpen] = useState(false);

  const [name, setName] = useState("");
  const [brand, setBrand] = useState("");
  const [weightCategory, setWeightCategory] = useState("");
  const [weightG, setWeightG] = useState("");
  const [lengthM, setLengthM] = useState("");
  const [suggestedNeedles, setSuggestedNeedles] = useState("");
  const [gaugeSts, setGaugeSts] = useState("");
  const [gaugeRows, setGaugeRows] = useState("");

  const load = async () => setYarns(await api.yarns.list());

  // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data fetch
  useEffect(() => { load(); }, []);

  function openAdd() {
    setName(""); setBrand(""); setWeightCategory(""); setWeightG("");
    setLengthM(""); setSuggestedNeedles(""); setGaugeSts(""); setGaugeRows("");
    setAddOpen(true);
  }

  async function handleAdd() {
    await api.yarns.create({
      name,
      brand,
      weight_category: weightCategory,
      weight_g: weightG ? parseInt(weightG) : undefined,
      length_m: lengthM ? parseInt(lengthM) : undefined,
      suggested_needles: suggestedNeedles,
      gauge_stitches: gaugeSts ? parseFloat(gaugeSts) : undefined,
      gauge_rows: gaugeRows ? parseFloat(gaugeRows) : undefined,
    });
    setAddOpen(false);
    load();
    toast.success("Włóczka dodana");
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Katalog włóczek</h1>
        <Button onClick={openAdd}><Plus className="mr-2 h-4 w-4" /> Dodaj włóczkę</Button>
      </div>

      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Producent</TableHead>
              <TableHead>Nazwa</TableHead>
              <TableHead>Grubość</TableHead>
              <TableHead className="text-right">Waga (g)</TableHead>
              <TableHead className="text-right">Długość (m)</TableHead>
              <TableHead>Druty</TableHead>
              <TableHead>Próbka (oczka/rzędy)</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {yarns.map((y) => (
              <TableRow key={y.id}>
                <TableCell>{y.brand}</TableCell>
                <TableCell>{y.name}</TableCell>
                <TableCell>{y.weight_category}</TableCell>
                <TableCell className="text-right">{y.weight_g}</TableCell>
                <TableCell className="text-right">{y.length_m}</TableCell>
                <TableCell>{y.suggested_needles}</TableCell>
                <TableCell>{y.gauge_stitches} / {y.gauge_rows}</TableCell>
              </TableRow>
            ))}
            {yarns.length === 0 && (
              <TableRow>
                <TableCell colSpan={7} className="text-center text-muted-foreground">
                  Katalog pusty
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </Card>

      <Dialog open={addOpen} onOpenChange={setAddOpen}>
        <DialogContent>
          <DialogHeader><DialogTitle>Dodaj włóczkę</DialogTitle></DialogHeader>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Producent</Label>
              <Input value={brand} onChange={(e) => setBrand(e.target.value)} />
            </div>
            <div>
              <Label>Nazwa *</Label>
              <Input value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <Label>Grubość</Label>
              <Input value={weightCategory} onChange={(e) => setWeightCategory(e.target.value)} placeholder="np. DK, Aran" />
            </div>
            <div>
              <Label>Waga motka (g)</Label>
              <Input type="number" value={weightG} onChange={(e) => setWeightG(e.target.value)} />
            </div>
            <div>
              <Label>Długość motka (m)</Label>
              <Input type="number" value={lengthM} onChange={(e) => setLengthM(e.target.value)} />
            </div>
            <div>
              <Label>Zalecane druty</Label>
              <Input value={suggestedNeedles} onChange={(e) => setSuggestedNeedles(e.target.value)} placeholder="np. 4-5 mm" />
            </div>
            <div>
              <Label>Próbka – oczka/10 cm</Label>
              <Input type="number" value={gaugeSts} onChange={(e) => setGaugeSts(e.target.value)} />
            </div>
            <div>
              <Label>Próbka – rzędy/10 cm</Label>
              <Input type="number" value={gaugeRows} onChange={(e) => setGaugeRows(e.target.value)} />
            </div>
          </div>
          <DialogFooter>
            <Button onClick={handleAdd} disabled={!name}>Dodaj</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
