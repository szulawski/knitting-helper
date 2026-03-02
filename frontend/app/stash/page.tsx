"use client";
import { useEffect, useState } from "react";
import { api, StashEntry, Yarn } from "@/lib/api";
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { toast } from "sonner";
import { Trash2, Pencil, Plus } from "lucide-react";

export default function StashPage() {
  const [stash, setStash] = useState<StashEntry[]>([]);
  const [, /* yarns */ ] = useState<Yarn[]>([]);
  const [brands, setBrands] = useState<string[]>([]);

  const [addOpen, setAddOpen] = useState(false);
  const [editEntry, setEditEntry] = useState<StashEntry | null>(null);

  // Add form
  const [selectedBrand, setSelectedBrand] = useState("");
  const [brandYarns, setBrandYarns] = useState<Yarn[]>([]);
  const [selectedYarnId, setSelectedYarnId] = useState("");
  const [colorway, setColorway] = useState("");
  const [dyeLot, setDyeLot] = useState("");
  const [skeins, setSkeins] = useState("");

  const load = async () => {
    const [s, _y, b] = await Promise.all([
      api.stash.list(),
      api.yarns.list(),
      api.yarns.brands(),
    ]);
    setStash(s);
    void _y; // loaded for future use
    setBrands(b);
  };

  // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data fetch
  useEffect(() => { load(); }, []);

  // When brand changes, load yarns for that brand
  async function handleBrandChange(brand: string) {
    setSelectedBrand(brand);
    setSelectedYarnId("");
    if (brand) {
      const yarnsList = await api.yarns.list(brand);
      setBrandYarns(yarnsList);
    } else {
      setBrandYarns([]);
    }
  }

  function openAdd() {
    setSelectedBrand("");
    setBrandYarns([]);
    setSelectedYarnId("");
    setColorway("");
    setDyeLot("");
    setSkeins("1");
    setAddOpen(true);
  }

  async function handleAdd() {
    await api.stash.create({
      yarn_id: parseInt(selectedYarnId),
      colorway,
      dye_lot: dyeLot,
      skeins: parseFloat(skeins),
    });
    setAddOpen(false);
    load();
    toast.success("Dodano do stashu");
  }

  function openEdit(entry: StashEntry) {
    setColorway(entry.colorway ?? "");
    setDyeLot(entry.dye_lot ?? "");
    setSkeins(String(entry.skeins));
    setEditEntry(entry);
  }

  async function handleEdit() {
    if (!editEntry) return;
    await api.stash.update(editEntry.id, {
      colorway,
      dye_lot: dyeLot,
      skeins: parseFloat(skeins),
    });
    setEditEntry(null);
    load();
    toast.success("Zaktualizowano");
  }

  async function handleDelete(id: number) {
    await api.stash.delete(id);
    load();
    toast.success("Usunięto z stashu");
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Mój Stash</h1>
        <Button onClick={openAdd}><Plus className="mr-2 h-4 w-4" /> Dodaj</Button>
      </div>

      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Producent</TableHead>
              <TableHead>Włóczka</TableHead>
              <TableHead>Colorway</TableHead>
              <TableHead>Barwnik</TableHead>
              <TableHead className="text-right">Motki</TableHead>
              <TableHead className="text-right">Metry</TableHead>
              <TableHead />
            </TableRow>
          </TableHeader>
          <TableBody>
            {stash.map((s) => (
              <TableRow key={s.id}>
                <TableCell>{s.brand}</TableCell>
                <TableCell>{s.yarn_name}</TableCell>
                <TableCell>{s.colorway}</TableCell>
                <TableCell>{s.dye_lot}</TableCell>
                <TableCell className="text-right">{s.skeins}</TableCell>
                <TableCell className="text-right">{s.total_meters}</TableCell>
                <TableCell className="flex gap-1 justify-end">
                  <Button variant="ghost" size="icon" onClick={() => openEdit(s)}>
                    <Pencil className="h-4 w-4" />
                  </Button>
                  <Button variant="ghost" size="icon" onClick={() => handleDelete(s.id)}>
                    <Trash2 className="h-4 w-4 text-destructive" />
                  </Button>
                </TableCell>
              </TableRow>
            ))}
            {stash.length === 0 && (
              <TableRow>
                <TableCell colSpan={7} className="text-center text-muted-foreground">
                  Stash pusty
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </Card>

      {/* Add dialog */}
      <Dialog open={addOpen} onOpenChange={setAddOpen}>
        <DialogContent>
          <DialogHeader><DialogTitle>Dodaj do stashu</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <div>
              <Label>Producent</Label>
              <Select value={selectedBrand} onValueChange={handleBrandChange}>
                <SelectTrigger><SelectValue placeholder="Wybierz producenta..." /></SelectTrigger>
                <SelectContent>
                  {brands.map((b) => (
                    <SelectItem key={b} value={b}>{b}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Włóczka</Label>
              <Select
                value={selectedYarnId}
                onValueChange={setSelectedYarnId}
                disabled={!selectedBrand}
              >
                <SelectTrigger>
                  <SelectValue placeholder={selectedBrand ? "Wybierz włóczkę..." : "Najpierw wybierz producenta"} />
                </SelectTrigger>
                <SelectContent>
                  {brandYarns.map((y) => (
                    <SelectItem key={y.id} value={String(y.id)}>
                      {y.name}{y.weight_category ? ` (${y.weight_category})` : ""}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Colorway</Label>
                <Input value={colorway} onChange={(e) => setColorway(e.target.value)} />
              </div>
              <div>
                <Label>Nr barwnika</Label>
                <Input value={dyeLot} onChange={(e) => setDyeLot(e.target.value)} />
              </div>
              <div>
                <Label>Liczba motków</Label>
                <Input type="number" step="0.5" value={skeins} onChange={(e) => setSkeins(e.target.value)} />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button onClick={handleAdd} disabled={!selectedYarnId || !skeins}>Dodaj</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Edit dialog */}
      <Dialog open={!!editEntry} onOpenChange={(o) => !o && setEditEntry(null)}>
        <DialogContent>
          <DialogHeader><DialogTitle>Edytuj wpis</DialogTitle></DialogHeader>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label>Colorway</Label>
                <Input value={colorway} onChange={(e) => setColorway(e.target.value)} />
              </div>
              <div>
                <Label>Nr barwnika</Label>
                <Input value={dyeLot} onChange={(e) => setDyeLot(e.target.value)} />
              </div>
              <div>
                <Label>Liczba motków</Label>
                <Input type="number" step="0.5" value={skeins} onChange={(e) => setSkeins(e.target.value)} />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button onClick={handleEdit}>Zapisz</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
