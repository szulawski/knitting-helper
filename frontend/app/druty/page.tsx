"use client";
import { useEffect, useState } from "react";
import { api, Needle, Cable } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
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

const CABLE_TYPES = ["Brak żyłki", "Stała żyłka", "Żyłka wymienna"];

export default function DrutyPage() {
  const [needles, setNeedles] = useState<Needle[]>([]);
  const [cables, setCables] = useState<Cable[]>([]);

  // Needle dialog
  const [needleDialogOpen, setNeedleDialogOpen] = useState(false);
  const [editNeedle, setEditNeedle] = useState<Needle | null>(null);
  const [sizeMm, setSizeMm] = useState("");
  const [brand, setBrand] = useState("");
  const [cableType, setCableType] = useState(CABLE_TYPES[0]);
  const [cableLength, setCableLength] = useState("0");

  // Cable dialog
  const [cableDialogOpen, setCableDialogOpen] = useState(false);
  const [cableLengthCm, setCableLengthCm] = useState("");
  const [cableBrand, setCableBrand] = useState("");
  const [compatibleBrand, setCompatibleBrand] = useState("");

  const load = async () => {
    const [n, c] = await Promise.all([api.needles.list(), api.cables.list()]);
    setNeedles(n);
    setCables(c);
  };

  // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data fetch
  useEffect(() => { load(); }, []);

  // ---- Needles ----
  function openAddNeedle() {
    setSizeMm(""); setBrand(""); setCableType(CABLE_TYPES[0]); setCableLength("0");
    setEditNeedle(null);
    setNeedleDialogOpen(true);
  }

  function openEditNeedle(n: Needle) {
    setSizeMm(String(n.size_mm));
    setBrand(n.brand ?? "");
    setCableType(n.cable_type);
    setCableLength(String(n.cable_length_cm));
    setEditNeedle(n);
    setNeedleDialogOpen(true);
  }

  async function handleSaveNeedle() {
    const data = {
      size_mm: parseFloat(sizeMm),
      brand,
      cable_type: cableType,
      cable_length_cm: parseInt(cableLength),
    };
    if (editNeedle) {
      await api.needles.update(editNeedle.id, data);
      toast.success("Drut zaktualizowany");
    } else {
      await api.needles.create(data);
      toast.success("Drut dodany");
    }
    setNeedleDialogOpen(false);
    load();
  }

  async function handleDeleteNeedle(id: number) {
    await api.needles.delete(id);
    load();
    toast.success("Drut usunięty");
  }

  // ---- Cables ----
  function openAddCable() {
    setCableLengthCm(""); setCableBrand(""); setCompatibleBrand("");
    setCableDialogOpen(true);
  }

  async function handleSaveCable() {
    await api.cables.create({
      length_cm: parseInt(cableLengthCm),
      brand: cableBrand,
      compatible_brand: compatibleBrand,
    });
    setCableDialogOpen(false);
    load();
    toast.success("Żyłka dodana");
  }

  async function handleDeleteCable(id: number) {
    await api.cables.delete(id);
    load();
    toast.success("Żyłka usunięta");
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Moje Druty</h1>

      <Tabs defaultValue="needles">
        <TabsList>
          <TabsTrigger value="needles">Druty</TabsTrigger>
          <TabsTrigger value="cables">Żyłki</TabsTrigger>
        </TabsList>

        {/* -------------------------------- NEEDLES -------------------------------- */}
        <TabsContent value="needles" className="space-y-3">
          <div className="flex justify-end">
            <Button onClick={openAddNeedle}><Plus className="mr-2 h-4 w-4" />Dodaj drut</Button>
          </div>
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Rozmiar (mm)</TableHead>
                  <TableHead>Producent</TableHead>
                  <TableHead>Typ żyłki</TableHead>
                  <TableHead className="text-right">Długość żyłki (cm)</TableHead>
                  <TableHead />
                </TableRow>
              </TableHeader>
              <TableBody>
                {needles.map((n) => (
                  <TableRow key={n.id}>
                    <TableCell>{n.size_mm}</TableCell>
                    <TableCell>{n.brand}</TableCell>
                    <TableCell>{n.cable_type}</TableCell>
                    <TableCell className="text-right">{n.cable_length_cm || "—"}</TableCell>
                    <TableCell className="flex gap-1 justify-end">
                      <Button variant="ghost" size="icon" onClick={() => openEditNeedle(n)}>
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="icon" onClick={() => handleDeleteNeedle(n.id)}>
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
                {needles.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center text-muted-foreground">Brak drutów</TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </Card>
        </TabsContent>

        {/* -------------------------------- CABLES -------------------------------- */}
        <TabsContent value="cables" className="space-y-3">
          <div className="flex justify-end">
            <Button onClick={openAddCable}><Plus className="mr-2 h-4 w-4" />Dodaj żyłkę</Button>
          </div>
          <Card>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="text-right">Długość (cm)</TableHead>
                  <TableHead>Producent</TableHead>
                  <TableHead>Kompatybilny z</TableHead>
                  <TableHead />
                </TableRow>
              </TableHeader>
              <TableBody>
                {cables.map((c) => (
                  <TableRow key={c.id}>
                    <TableCell className="text-right">{c.length_cm}</TableCell>
                    <TableCell>{c.brand}</TableCell>
                    <TableCell>{c.compatible_brand}</TableCell>
                    <TableCell className="flex justify-end">
                      <Button variant="ghost" size="icon" onClick={() => handleDeleteCable(c.id)}>
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
                {cables.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center text-muted-foreground">Brak żyłek</TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Needle dialog */}
      <Dialog open={needleDialogOpen} onOpenChange={setNeedleDialogOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{editNeedle ? "Edytuj drut" : "Dodaj drut"}</DialogTitle>
          </DialogHeader>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Rozmiar (mm) *</Label>
              <Input type="number" step="0.25" value={sizeMm} onChange={(e) => setSizeMm(e.target.value)} />
            </div>
            <div>
              <Label>Producent</Label>
              <Input value={brand} onChange={(e) => setBrand(e.target.value)} />
            </div>
            <div>
              <Label>Typ żyłki</Label>
              <Select value={cableType} onValueChange={setCableType}>
                <SelectTrigger><SelectValue /></SelectTrigger>
                <SelectContent>
                  {CABLE_TYPES.map((t) => (
                    <SelectItem key={t} value={t}>{t}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div>
              <Label>Długość żyłki (cm)</Label>
              <Input type="number" value={cableLength} onChange={(e) => setCableLength(e.target.value)} />
            </div>
          </div>
          <DialogFooter>
            <Button onClick={handleSaveNeedle} disabled={!sizeMm}>Zapisz</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Cable dialog */}
      <Dialog open={cableDialogOpen} onOpenChange={setCableDialogOpen}>
        <DialogContent>
          <DialogHeader><DialogTitle>Dodaj żyłkę</DialogTitle></DialogHeader>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label>Długość (cm) *</Label>
              <Input type="number" value={cableLengthCm} onChange={(e) => setCableLengthCm(e.target.value)} />
            </div>
            <div>
              <Label>Producent</Label>
              <Input value={cableBrand} onChange={(e) => setCableBrand(e.target.value)} />
            </div>
            <div>
              <Label>Kompatybilny z</Label>
              <Input value={compatibleBrand} onChange={(e) => setCompatibleBrand(e.target.value)} />
            </div>
          </div>
          <DialogFooter>
            <Button onClick={handleSaveCable} disabled={!cableLengthCm}>Dodaj</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
