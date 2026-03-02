"use client";
import { useEffect, useState } from "react";
import { api, Project, Yarn, StashEntry, PatternData, YarnCheck } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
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
import { Textarea } from "@/components/ui/textarea";
import { toast } from "sonner";
import { Trash2, Pencil, Eye, Plus } from "lucide-react";
import { YARN_WEIGHT_TABLE } from "@/lib/gauge-table";

const STATUS_COLORS: Record<string, string> = {
  Planowany: "secondary",
  "W trakcie": "default",
  Ukończony: "outline",
};

// ---------------------------------------------------------------------------
// Helper: step labels
// ---------------------------------------------------------------------------
const STEPS = ["Wzór", "Konfiguracja", "Generuj", "Szczegóły"];

export default function ProjektyPage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [, /* yarns */] = useState<Yarn[]>([]);
  const [stash, setStash] = useState<StashEntry[]>([]);

  // Wizard state
  const [wizardOpen, setWizardOpen] = useState(false);
  const [step, setStep] = useState(0);

  // Step 0 – pattern input
  const [patternText, setPatternText] = useState("");
  const [patternFile, setPatternFile] = useState<File | null>(null);
  const [rawText, setRawText] = useState("");
  const [parsing, setParsing] = useState(false);
  const [parsed, setParsed] = useState<PatternData | null>(null);

  // Step 1 – configuration
  const [projectName, setProjectName] = useState("");
  const [selectedYarnId, setSelectedYarnId] = useState<number | null>(null);
  const [selectedCastOn, setSelectedCastOn] = useState<number | null>(null);
  const [requiredYarnG, setRequiredYarnG] = useState("");

  // Step 1 – customisation sub-form
  const [customising, setCustomising] = useState(false);
  const [customPath, setCustomPath] = useState<"needles" | "dimensions">("needles");
  // Path A: needle/yarn change
  const [userNeedleMm, setUserNeedleMm] = useState("");
  const [guessWeight, setGuessWeight] = useState("");
  const [userGaugeSts, setUserGaugeSts] = useState("");
  const [userGaugeRows, setUserGaugeRows] = useState("");
  const [origGaugeOverride, setOrigGaugeOverride] = useState("");
  // Path B: target dimensions
  const [dimType, setDimType] = useState<"circumference" | "width">("circumference");
  const [targetDimension, setTargetDimension] = useState("");
  const [targetLength, setTargetLength] = useState("");

  // Step 2 – generation
  const [calcResult, setCalcResult] = useState<{
    new_stitches: number;
    new_rows: number;
    target_width_cm: number;
    target_length_cm: number;
  } | null>(null);
  const [generatingInstruction, setGeneratingInstruction] = useState(false);
  const [instruction, setInstruction] = useState("");
  const [savedProjectId, setSavedProjectId] = useState<number | null>(null);

  // Detail view
  const [detailProject, setDetailProject] = useState<Project | null>(null);
  const [yarnCheck, setYarnCheck] = useState<YarnCheck | null>(null);
  const [regenerating, setRegenerating] = useState(false);

  // Edit status
  const [editStatusId, setEditStatusId] = useState<number | null>(null);
  const [newStatus, setNewStatus] = useState("");

  const load = async () => {
    const [p, y, s] = await Promise.all([api.projects.list(), api.yarns.list(), api.stash.list()]);
    setProjects(p);
    void y; // loaded for future use
    setStash(s);
  };

  useEffect(() => { load(); }, []);

  // -------------------------------------------------------------------------
  // Wizard helpers
  // -------------------------------------------------------------------------
  function openWizard() {
    setStep(0);
    setPatternText("");
    setPatternFile(null);
    setRawText("");
    setParsed(null);
    setProjectName("");
    setSelectedYarnId(null);
    setSelectedCastOn(null);
    setRequiredYarnG("");
    setCustomising(false);
    setCustomPath("needles");
    setUserNeedleMm("");
    setGuessWeight("");
    setUserGaugeSts("");
    setUserGaugeRows("");
    setOrigGaugeOverride("");
    setDimType("circumference");
    setTargetDimension("");
    setTargetLength("");
    setCalcResult(null);
    setInstruction("");
    setSavedProjectId(null);
    setWizardOpen(true);
  }

  async function handleParse() {
    setParsing(true);
    try {
      let result: PatternData;
      if (patternFile) {
        result = await api.ai.parsePdf(patternFile);
        setRawText(result.raw_text ?? "");
      } else {
        result = await api.ai.parseText(patternText);
        setRawText(patternText);
      }
      setParsed(result);
      // Pre-fill yarn grams from parsed pattern (smallest size)
      if (result.yarn_grams_smallest > 0) {
        setRequiredYarnG(String(result.yarn_grams_smallest));
      }
      setStep(1);
    } catch (e: unknown) {
      toast.error(`Błąd parsowania: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setParsing(false);
    }
  }

  async function handleCalculateAndSave() {
    if (!parsed || !selectedYarnId) return;
    const orig_sts = selectedCastOn ?? parsed.cast_on_sts_smallest ?? 0;
    const origGauge = parseFloat(origGaugeOverride) || parsed.gauge_sts || 0;
    const myGaugeSts = parseFloat(userGaugeSts) || 0;
    const myGaugeRows = parseFloat(userGaugeRows) || 0;
    const length = parseFloat(targetLength) || 0;
    const repeat = parsed.stitch_repeat || 1;
    const roundR = (n: number) => repeat > 1 ? Math.round(n / repeat) * repeat : n;

    // Compute selected size index (1-based) and label
    const _stsNums = parsed.all_cast_on_sts
      ? parsed.all_cast_on_sts.split(/[-\/,\s]+/).map((s) => parseInt(s.trim())).filter((n) => !isNaN(n) && n > 10)
      : [];
    const _sizeLabels = parsed.size_labels
      ? parsed.size_labels.split(";").map((s) => s.trim())
      : [];
    const sizeIdx1 = _stsNums.indexOf(orig_sts);  // 0-based
    const selectedSizeIndex = sizeIdx1 >= 0 ? sizeIdx1 + 1 : undefined;  // 1-based
    const selectedSizeLabel = sizeIdx1 >= 0 ? (_sizeLabels[sizeIdx1] || `Rozm. ${sizeIdx1 + 1}`) : undefined;

    // If user chose to customise
    if (customising) {
      if (customPath === "needles") {
        // Path A: different needles/yarn → need gauge
        if (!myGaugeSts) {
          toast.error("Podaj swoją próbkę (oczka/10 cm)");
          return;
        }
        const calc = await api.calculator.adapt({
          orig_stitches: orig_sts,
          orig_gauge: origGauge,
          my_gauge: myGaugeSts,
          orig_rows: 0,
          orig_row_gauge: parsed.gauge_rows || myGaugeRows || 1,
          my_row_gauge: myGaugeRows || myGaugeSts,
          target_width_cm: 0,
          target_length_cm: length,
        });
        const roundedSts = roundR(calc.new_stitches);
        setCalcResult({ ...calc, new_stitches: roundedSts });
        const { id } = await api.projects.create({
          project_name: projectName,
          pattern_name: parsed.pattern_name,
          status: "Planowany",
          orig_yarn: parsed.suggested_yarn,
          orig_gauge_sts: origGauge,
          orig_gauge_rows: parsed.gauge_rows,
          orig_cast_on: orig_sts,
          user_yarn_id: selectedYarnId,
          user_gauge_sts: myGaugeSts,
          user_gauge_rows: myGaugeRows,
          target_width_cm: calc.target_width_cm,
          target_length_cm: length,
          calc_cast_on: roundedSts,
          calc_rows: calc.new_rows,
          original_text: rawText || undefined,
          required_yarn_g: requiredYarnG ? parseInt(requiredYarnG) : undefined,
          user_needle_mm: parseFloat(userNeedleMm) || undefined,
          orig_needle_mm: parsed.main_needles_mm || undefined,
          selected_size_index: selectedSizeIndex,
          selected_size_label: selectedSizeLabel,
          all_heights_cm: parsed.all_heights_cm || undefined,
          all_total_lengths_cm: parsed.all_total_lengths_cm || undefined,
          garment_type: parsed.garment_type || 'other',
        });
        setSavedProjectId(id);
      } else {
        // Path B: target dimensions → compute from cm
        const dim = parseFloat(targetDimension) || 0;
        if (!dim) {
          toast.error("Podaj docelowy wymiar (cm)");
          return;
        }
        if (!myGaugeSts) {
          toast.error("Podaj swoją próbkę (oczka/10 cm)");
          return;
        }
        const calc = await api.calculator.adapt({
          orig_stitches: orig_sts,
          orig_gauge: origGauge,
          my_gauge: myGaugeSts,
          orig_rows: 0,
          orig_row_gauge: parsed.gauge_rows || myGaugeRows || 1,
          my_row_gauge: myGaugeRows || myGaugeSts,
          target_width_cm: dim,
          target_length_cm: length,
        });
        const roundedStsB = roundR(calc.new_stitches);
        setCalcResult({ ...calc, new_stitches: roundedStsB });
        const { id } = await api.projects.create({
          project_name: projectName,
          pattern_name: parsed.pattern_name,
          status: "Planowany",
          orig_yarn: parsed.suggested_yarn,
          orig_gauge_sts: origGauge,
          orig_gauge_rows: parsed.gauge_rows,
          orig_cast_on: orig_sts,
          user_yarn_id: selectedYarnId,
          user_gauge_sts: myGaugeSts,
          user_gauge_rows: myGaugeRows,
          target_width_cm: dim,
          target_length_cm: length,
          calc_cast_on: roundedStsB,
          calc_rows: calc.new_rows,
          original_text: rawText || undefined,
          required_yarn_g: requiredYarnG ? parseInt(requiredYarnG) : undefined,
          user_needle_mm: parseFloat(userNeedleMm) || undefined,
          orig_needle_mm: parsed.main_needles_mm || undefined,
          selected_size_index: selectedSizeIndex,
          selected_size_label: selectedSizeLabel,
          all_heights_cm: parsed.all_heights_cm || undefined,
          all_total_lengths_cm: parsed.all_total_lengths_cm || undefined,
          garment_type: parsed.garment_type || 'other',
        });
        setSavedProjectId(id);
      }
    } else {
      // No customisation — save as-is from original pattern
      setCalcResult({
        new_stitches: orig_sts,
        new_rows: 0,
        target_width_cm: origGauge ? Math.round(orig_sts / origGauge * 10 * 10) / 10 : 0,
        target_length_cm: 0,
      });
      const { id } = await api.projects.create({
        project_name: projectName,
        pattern_name: parsed.pattern_name,
        status: "Planowany",
        orig_yarn: parsed.suggested_yarn,
        orig_gauge_sts: origGauge,
        orig_gauge_rows: parsed.gauge_rows,
        orig_cast_on: orig_sts,
        user_yarn_id: selectedYarnId,
        user_gauge_sts: origGauge,
        user_gauge_rows: parsed.gauge_rows,
        target_width_cm: origGauge ? Math.round(orig_sts / origGauge * 10 * 10) / 10 : 0,
        target_length_cm: 0,
        calc_cast_on: orig_sts,
        calc_rows: 0,
        original_text: rawText || undefined,
        required_yarn_g: requiredYarnG ? parseInt(requiredYarnG) : undefined,
        orig_needle_mm: parsed.main_needles_mm || undefined,
        selected_size_index: selectedSizeIndex,
        selected_size_label: selectedSizeLabel,
        all_heights_cm: parsed.all_heights_cm || undefined,
        all_total_lengths_cm: parsed.all_total_lengths_cm || undefined,
        garment_type: parsed.garment_type || 'other',
      });
      setSavedProjectId(id);
    }
    setStep(2);
  }

  async function handleGenerateInstruction() {
    if (!savedProjectId) return;
    setGeneratingInstruction(true);
    try {
      const { instruction: text } = await api.ai.generateInstruction(savedProjectId);
      setInstruction(text);
      setStep(3);
    } catch (e: unknown) {
      toast.error(`Błąd generowania: ${e instanceof Error ? e.message : String(e)}`);
    } finally {
      setGeneratingInstruction(false);
    }
  }

  function handleWizardDone() {
    setWizardOpen(false);
    load();
    toast.success("Projekt zapisany!");
  }

  // -------------------------------------------------------------------------
  // Detail view
  // -------------------------------------------------------------------------
  async function openDetail(id: number) {
    const p = await api.projects.get(id);
    setDetailProject(p);
    setYarnCheck(null);
    if (p.user_yarn_id) {
      try {
        const check = await api.projects.yarnCheck(id);
        setYarnCheck(check);
      } catch {
        // yarn check not critical
      }
    }
  }

  async function handleRegenerate() {
    if (!detailProject) return;
    setRegenerating(true);
    try {
      const { instruction: text } = await api.ai.generateInstruction(detailProject.id);
      setDetailProject({ ...detailProject, generated_instruction: text });
      toast.success("Instrukcja zaktualizowana");
    } catch {
      toast.error("Błąd regenerowania instrukcji");
    } finally {
      setRegenerating(false);
    }
  }

  // -------------------------------------------------------------------------
  // Delete
  // -------------------------------------------------------------------------
  async function handleDelete(id: number) {
    await api.projects.delete(id);
    toast.success("Projekt usunięty");
    load();
  }

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Moje Projekty</h1>
        <Button onClick={openWizard}>
          <Plus className="mr-2 h-4 w-4" /> Nowy projekt
        </Button>
      </div>

      {/* Project list */}
      <div className="grid gap-3">
        {projects.map((p) => (
          <Card key={p.id} className="flex items-center justify-between p-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="font-semibold">{p.project_name}</span>
                <Badge variant={(STATUS_COLORS[p.status] as "default" | "secondary" | "outline") ?? "default"}>
                  {p.status}
                </Badge>
              </div>
              <p className="text-sm text-muted-foreground">
                {p.pattern_name} · {p.yarn_name}
              </p>
            </div>
            <div className="flex gap-2">
              <Button variant="ghost" size="icon" onClick={() => openDetail(p.id)}>
                <Eye className="h-4 w-4" />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                onClick={() => {
                  setEditStatusId(p.id);
                  setNewStatus(p.status);
                }}
              >
                <Pencil className="h-4 w-4" />
              </Button>
              <Button variant="ghost" size="icon" onClick={() => handleDelete(p.id)}>
                <Trash2 className="h-4 w-4 text-destructive" />
              </Button>
            </div>
          </Card>
        ))}
        {projects.length === 0 && (
          <p className="text-muted-foreground">Brak projektów. Dodaj pierwszy!</p>
        )}
      </div>

      {/* ----------------------------------------------------------------- */}
      {/* WIZARD                                                              */}
      {/* ----------------------------------------------------------------- */}
      <Dialog open={wizardOpen} onOpenChange={setWizardOpen}>
        <DialogContent className="w-[95vw] max-w-3xl max-h-[90vh] flex flex-col">
          <DialogHeader>
            <DialogTitle>Nowy projekt – krok {step + 1}/4: {STEPS[step]}</DialogTitle>
          </DialogHeader>

          <div className={`flex-1 min-h-0 ${step === 1 ? "flex flex-col" : "overflow-y-auto pr-1"}`}>
          {/* Step 0: Upload / paste pattern */}
          {step === 0 && (
            <div className="space-y-4">
              <div>
                <Label>Wklej tekst wzoru</Label>
                <Textarea
                  rows={8}
                  value={patternText}
                  onChange={(e) => setPatternText(e.target.value)}
                  placeholder="Wklej tekst wzoru tutaj..."
                />
              </div>
              <div>
                <Label>lub wgraj PDF</Label>
                <Input
                  type="file"
                  accept=".pdf"
                  onChange={(e) => setPatternFile(e.target.files?.[0] ?? null)}
                />
              </div>
              <DialogFooter>
                <Button onClick={handleParse} disabled={parsing || (!patternText && !patternFile)}>
                  {parsing ? "Analizuję..." : "Analizuj wzór →"}
                </Button>
              </DialogFooter>
            </div>
          )}

          {/* Step 1: Configure */}
          {step === 1 && parsed && (() => {
            // Computed values for live preview
            const origGauge = parseFloat(origGaugeOverride) || parsed.gauge_sts || 0;
            const origSts = selectedCastOn ?? parsed.cast_on_sts_smallest ?? 0;
            const myGauge = parseFloat(userGaugeSts) || 0;
            const dim = parseFloat(targetDimension) || 0;
            const repeat = parsed.stitch_repeat || 1;

            // Helper: round to nearest multiple of stitch repeat
            const roundToRepeat = (n: number) => repeat > 1 ? Math.round(n / repeat) * repeat : Math.round(n);

            // Live stitch preview
            let previewSts: number | null = null;
            let previewFormula = "";
            let previewRounded = false;
            if (customising && customPath === "needles" && myGauge && origGauge) {
              const raw = origSts * myGauge / origGauge;
              previewSts = roundToRepeat(raw);
              previewFormula = `${origSts} × (${myGauge} / ${origGauge}) = ${Math.round(raw)}`;
              previewRounded = repeat > 1 && previewSts !== Math.round(raw);
            } else if (customising && customPath === "dimensions" && dim && myGauge) {
              const raw = dim * myGauge / 10;
              previewSts = roundToRepeat(raw);
              previewFormula = `${dim} cm × ${myGauge} / 10 = ${Math.round(raw)}`;
              previewRounded = repeat > 1 && previewSts !== Math.round(raw);
            }

            // Needle-ratio gauge estimation (same yarn, different needles)
            const needleGaugeEstimate = (() => {
              const mm = parseFloat(userNeedleMm);
              const origNeedle = parsed.main_needles_mm;
              if (!mm || !origNeedle || !origGauge || mm === origNeedle) return null;
              // Empirical power law: gauge ~ needle^(-0.7)
              return Math.round(origGauge * Math.pow(origNeedle / mm, 0.7) * 10) / 10;
            })();

            // CYC auto-gauge (still useful for Path B where there's no orig needle context)
            // CYC auto-gauge kept for reference but unused in current UI
            void (() => {
              const mm = parseFloat(userNeedleMm);
              if (!mm || !guessWeight) return null;
              const w = YARN_WEIGHT_TABLE.find((w) => w.label === guessWeight);
              if (!w) return null;
              const closest = w.needles.reduce((prev, curr) =>
                Math.abs(curr.mm - mm) < Math.abs(prev.mm - mm) ? curr : prev
              );
              return Math.abs(closest.mm - mm) <= 1.0 ? closest.sts : null;
            })();

            // Parse sizes: match cast-on sts to size labels
            const stsNumbers = parsed.all_cast_on_sts
              ? parsed.all_cast_on_sts
                  .split(/[-\/,\s]+/).map((s) => parseInt(s.trim())).filter((n) => !isNaN(n) && n > 10)
              : [];
            const sizeLabels = parsed.size_labels
              ? parsed.size_labels.split(";").map((s) => s.trim())
              : [];
            // Build unique size entries: [{sts, label}]
            const sizeEntries: { sts: number; label: string }[] = [];
            const seenSts = new Set<number>();
            stsNumbers.forEach((n, i) => {
              if (!seenSts.has(n)) {
                seenSts.add(n);
                sizeEntries.push({ sts: n, label: sizeLabels[i] || "" });
              }
            });

            return (
            <div className="flex-1 min-h-0 overflow-y-auto space-y-5 pr-1">

              {/* ── AI parsed info card ── */}
              <Card className="bg-muted/40 p-4 text-sm space-y-1">
                <p><strong>Wzór:</strong> {parsed.pattern_name}</p>
                <p><strong>Włóczka wzoru:</strong> {parsed.suggested_yarn} · druty {parsed.main_needles_mm} mm</p>
                <p><strong>Próbka wzoru:</strong> {parsed.gauge_sts} oczek / {parsed.gauge_rows} rzędów na 10 cm</p>
                <p><strong>Oczka:</strong> {parsed.all_cast_on_sts || parsed.cast_on_sts_smallest}
                  {parsed.yarn_grams_all_sizes && <> · <strong>Włóczka:</strong> {parsed.yarn_grams_all_sizes} g</>}
                  {repeat > 1 && <> · <strong>Ścieg:</strong> powtórzenie ×{repeat}{repeat === 4 ? " (ściągacz 2×2)" : repeat === 2 ? " (ściągacz 1×1)" : ""}</>}
                </p>
              </Card>

              {/* ── Basic fields: size, name, yarn ── */}
              <div className="grid grid-cols-2 gap-4">
                {sizeEntries.length > 1 && (
                  <div className="col-span-2">
                    <Label>Rozmiar wzoru</Label>
                    <Select
                      value={selectedCastOn !== null ? String(selectedCastOn) : String(parsed.cast_on_sts_smallest)}
                      onValueChange={(v) => setSelectedCastOn(parseInt(v))}
                    >
                      <SelectTrigger><SelectValue /></SelectTrigger>
                      <SelectContent>
                        {sizeEntries.map((entry, i) => (
                          <SelectItem key={i} value={String(entry.sts)}>
                            {entry.label || `Rozm. ${i + 1}`} — {entry.sts} oczek
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                )}

                <div>
                  <Label>Nazwa projektu</Label>
                  <Input value={projectName} onChange={(e) => setProjectName(e.target.value)} />
                </div>

                <div>
                  <Label>Moja włóczka (ze stasha)</Label>
                  <Select onValueChange={(v) => {
                    const entry = stash.find((s) => s.id === parseInt(v));
                    if (!entry) return;
                    setSelectedYarnId(entry.yarn_id);
                  }}>
                    <SelectTrigger><SelectValue placeholder="Wybierz..." /></SelectTrigger>
                    <SelectContent>
                      {stash.map((s) => (
                        <SelectItem key={s.id} value={String(s.id)}>
                          {s.brand} {s.yarn_name}
                          {s.colorway ? ` – ${s.colorway}` : ""}
                          {` (${s.skeins} ${s.skeins === 1 ? "motek" : s.skeins % 10 >= 2 && s.skeins % 10 <= 4 && (s.skeins % 100 < 10 || s.skeins % 100 >= 20) ? "motki" : "motków"}, ~${s.total_meters} m)`}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {stash.length === 0 && (
                    <p className="text-xs text-muted-foreground mt-1">Brak włóczek w stashu — dodaj w sekcji Stash.</p>
                  )}
                </div>
              </div>

              {/* ── Customise toggle ── */}
              {!customising ? (
                <div className="flex items-center gap-3">
                  <Button variant="outline" size="sm" onClick={() => setCustomising(true)}>
                    ✏️ Chcę dostosować wzór
                  </Button>
                  <span className="text-xs text-muted-foreground">
                    Zmiana drutów, włóczki lub wymiarów? Kliknij tutaj.
                  </span>
                </div>
              ) : (
                <div className="rounded-lg border p-4 space-y-4">
                  <div className="flex items-center justify-between">
                    <p className="font-semibold text-sm">Dostosowanie wzoru</p>
                    <Button variant="ghost" size="sm" className="h-7 text-xs"
                      onClick={() => { setCustomising(false); setUserGaugeSts(""); setTargetDimension(""); }}>
                      ✕ Anuluj
                    </Button>
                  </div>

                  {/* Path selector */}
                  <div className="flex gap-2">
                    <Button
                      variant={customPath === "needles" ? "default" : "outline"}
                      size="sm"
                      onClick={() => setCustomPath("needles")}
                    >
                      🧶 Zmieniam druty / włóczkę
                    </Button>
                    <Button
                      variant={customPath === "dimensions" ? "default" : "outline"}
                      size="sm"
                      onClick={() => setCustomPath("dimensions")}
                    >
                      📐 Chcę konkretne wymiary
                    </Button>
                  </div>

                  {/* ── Path A: Different needles/yarn ── */}
                  {customPath === "needles" && (
                    <div className="space-y-4">
                      <p className="text-sm text-muted-foreground">
                        Wzór jest na druty <strong>{parsed.main_needles_mm} mm</strong>.
                        Na jakich drutach będziesz dziergać?
                      </p>

                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <Label>Moje druty (mm)</Label>
                          <Input type="number" step="0.25" placeholder="np. 3.0"
                            value={userNeedleMm} onChange={(e) => setUserNeedleMm(e.target.value)} />
                        </div>
                        <div>
                          <Label>Moja próbka (oczka/10 cm)</Label>
                          <Input type="number"
                            placeholder={needleGaugeEstimate ? `~${needleGaugeEstimate} (szacunek)` : "np. 28"}
                            value={userGaugeSts} onChange={(e) => setUserGaugeSts(e.target.value)} />
                          {needleGaugeEstimate && !userGaugeSts && (
                            <button type="button" className="text-xs text-primary underline mt-1"
                              onClick={() => setUserGaugeSts(String(needleGaugeEstimate))}>
                              Użyj szacunku: ~{needleGaugeEstimate} oczek
                              <span className="text-muted-foreground ml-1">
                                ({parsed.gauge_sts} × {parsed.main_needles_mm}/{userNeedleMm})
                              </span>
                            </button>
                          )}
                          {!needleGaugeEstimate && !userGaugeSts && (
                            <p className="text-xs text-muted-foreground mt-1">
                              Najlepiej zrób próbkę — wpisz ile oczek masz na 10 cm
                            </p>
                          )}
                        </div>
                      </div>

                      {/* Orig gauge override */}
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-muted-foreground">Próbka wzoru:</span>
                        <Input type="number" className="h-7 w-20 text-sm px-1"
                          placeholder={String(parsed.gauge_sts ?? "")}
                          value={origGaugeOverride}
                          onChange={(e) => setOrigGaugeOverride(e.target.value)} />
                        <span className="text-muted-foreground">oczek/10 cm</span>
                        {origGaugeOverride && origGaugeOverride !== String(parsed.gauge_sts) && (
                          <span className="text-xs text-amber-600">(zmieniono z {parsed.gauge_sts})</span>
                        )}
                        {!origGaugeOverride && (
                          <span className="text-xs text-muted-foreground">(AI odczytał {parsed.gauge_sts} — zmień jeśli wzór jest np. w ściągaczu)</span>
                        )}
                      </div>

                      {/* Row gauge (optional) */}
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-muted-foreground">Moje rzędy/10 cm:</span>
                        <Input type="number" className="h-7 w-20 text-sm px-1" placeholder="opcjonalnie"
                          value={userGaugeRows} onChange={(e) => setUserGaugeRows(e.target.value)} />
                        <span className="text-muted-foreground">rzędów/10 cm</span>
                      </div>

                      {/* Live preview */}
                      {previewSts !== null && (
                        <Card className="bg-green-50 dark:bg-green-950/30 border-green-300 p-3">
                          <p className="text-sm font-semibold text-green-800 dark:text-green-300">
                            📊 Wynik: nabierz <span className="text-lg">{previewSts}</span> oczek
                          </p>
                          <p className="text-xs text-green-700 dark:text-green-400 mt-1">
                            {previewFormula}
                            {previewRounded && ` → ${previewSts} (zaokr. do ×${repeat}, ${repeat === 4 ? "ściągacz 2×2" : repeat === 2 ? "ściągacz 1×1" : `powtórzenie wzoru`})`}
                          </p>
                        </Card>
                      )}
                    </div>
                  )}

                  {/* ── Path B: Target dimensions ── */}
                  {customPath === "dimensions" && (
                    <div className="space-y-4">
                      <p className="text-sm text-muted-foreground">
                        Podaj docelowe wymiary — kalkulator wyliczy ile oczek nabrać.
                      </p>

                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <Label>Typ wymiaru</Label>
                          <Select value={dimType} onValueChange={(v) => setDimType(v as "circumference" | "width")}>
                            <SelectTrigger><SelectValue /></SelectTrigger>
                            <SelectContent>
                              <SelectItem value="circumference">Obwód (czapka, rękaw…)</SelectItem>
                              <SelectItem value="width">Szerokość (kocyk, panel…)</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        <div>
                          <Label>{dimType === "circumference" ? "Obwód" : "Szerokość"} (cm)</Label>
                          <Input type="number" placeholder="np. 40"
                            value={targetDimension} onChange={(e) => setTargetDimension(e.target.value)} />
                        </div>
                        <div>
                          <Label>Docelowa długość (cm)
                            <span className="ml-1 text-xs text-muted-foreground font-normal">(opcjonalnie)</span>
                          </Label>
                          <Input type="number" placeholder="np. 20"
                            value={targetLength} onChange={(e) => setTargetLength(e.target.value)} />
                        </div>
                        <div>
                          <Label>Moja próbka (oczka/10 cm)</Label>
                          <Input type="number" placeholder="np. 28"
                            value={userGaugeSts} onChange={(e) => setUserGaugeSts(e.target.value)} />
                        </div>
                      </div>

                      {/* Gauge helper */}
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-muted-foreground">Nie znasz próbki? Wybierz grubość włóczki:</span>
                        <Select value={guessWeight} onValueChange={setGuessWeight}>
                          <SelectTrigger className="w-48 h-8 text-sm"><SelectValue placeholder="Grubość..." /></SelectTrigger>
                          <SelectContent>
                            {YARN_WEIGHT_TABLE.map((w) => (
                              <SelectItem key={w.label} value={w.label}>{w.label}</SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                        {guessWeight && (() => {
                          const w = YARN_WEIGHT_TABLE.find((w) => w.label === guessWeight);
                          if (!w) return null;
                          const mid = w.needles[Math.floor(w.needles.length / 2)];
                          return (
                            <button type="button" className="text-xs text-primary underline"
                              onClick={() => setUserGaugeSts(String(mid.sts))}>
                              Użyj ~{mid.sts} oczek (typowe dla {guessWeight})
                            </button>
                          );
                        })()}
                      </div>

                      {/* Live preview */}
                      {previewSts !== null && (
                        <Card className="bg-green-50 dark:bg-green-950/30 border-green-300 p-3">
                          <p className="text-sm font-semibold text-green-800 dark:text-green-300">
                            📊 Wynik: nabierz <span className="text-lg">{previewSts}</span> oczek
                          </p>
                          <p className="text-xs text-green-700 dark:text-green-400 mt-1">
                            {previewFormula}
                            {previewRounded && ` → ${previewSts} (zaokr. do ×${repeat}, ${repeat === 4 ? "ściągacz 2×2" : repeat === 2 ? "ściągacz 1×1" : `powtórzenie wzoru`})`}
                          </p>
                        </Card>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* ── Footer ── */}
              <DialogFooter>
                <Button variant="outline" onClick={() => setStep(0)}>← Wstecz</Button>
                {!customising ? (
                  <Button
                    onClick={handleCalculateAndSave}
                    disabled={!projectName || !selectedYarnId}
                  >
                    Zapisz wg wzoru →
                  </Button>
                ) : (
                  <Button
                    onClick={handleCalculateAndSave}
                    disabled={!projectName || !selectedYarnId || !userGaugeSts}
                  >
                    Oblicz i zapisz →
                  </Button>
                )}
              </DialogFooter>

            </div>
            );
          })()}

          {/* Step 2: Generate instruction */}
          {step === 2 && calcResult && (
            <div className="space-y-4">
              <Card className="bg-muted/40 p-3 text-sm space-y-1">
                <p><strong>Nowe oczka:</strong> {calcResult.new_stitches}</p>
                <p><strong>Nowe rzędy:</strong> {calcResult.new_rows}</p>
                <p><strong>Szacowana szerokość:</strong> {calcResult.target_width_cm} cm</p>
                <p><strong>Docelowa długość:</strong> {calcResult.target_length_cm} cm</p>
              </Card>
              <DialogFooter>
                <Button variant="outline" onClick={() => setStep(1)}>← Wstecz</Button>
                <Button onClick={handleGenerateInstruction} disabled={generatingInstruction}>
                  {generatingInstruction ? "Generuję instrukcję AI..." : "Generuj instrukcję →"}
                </Button>
              </DialogFooter>
            </div>
          )}

          {/* Step 3: Result */}
          {step === 3 && (
            <div className="space-y-4">
              <div
                className="max-h-96 overflow-y-auto rounded border p-3 text-sm instruction-html"
                dangerouslySetInnerHTML={{ __html: instruction }}
              />
              <DialogFooter>
                <Button onClick={handleWizardDone}>Gotowe ✓</Button>
              </DialogFooter>
            </div>
          )}
          </div>
        </DialogContent>
      </Dialog>

      {/* ----------------------------------------------------------------- */}
      {/* DETAIL VIEW                                                         */}
      {/* ----------------------------------------------------------------- */}
      <Dialog open={!!detailProject} onOpenChange={(o) => !o && setDetailProject(null)}>
        {detailProject && (
          <DialogContent className="max-w-2xl">
            <DialogHeader>
              <DialogTitle>{detailProject.project_name}</DialogTitle>
            </DialogHeader>
            <div className="space-y-3 text-sm">
              <div className="grid grid-cols-2 gap-2">
                <p><strong>Wzór:</strong> {detailProject.pattern_name}</p>
                <p><strong>Status:</strong> {detailProject.status}</p>
                <p><strong>Oryg. włóczka:</strong> {detailProject.orig_yarn}</p>
                <p><strong>Oryg. oczka:</strong> {detailProject.orig_cast_on}</p>
                <p><strong>Nowe oczka:</strong> {detailProject.calc_cast_on}</p>
                <p><strong>Nowe rzędy:</strong> {detailProject.calc_rows}</p>
                <p><strong>Szerokość:</strong> {detailProject.target_width_cm} cm</p>
                <p><strong>Długość:</strong> {detailProject.target_length_cm} cm</p>
              </div>

              {/* Yarn sufficiency check */}
              {yarnCheck && !yarnCheck.error && (
                <div className={`rounded-lg border p-3 text-sm ${
                  yarnCheck.sufficient
                    ? "border-green-300 bg-green-50 dark:bg-green-950/30"
                    : "border-red-300 bg-red-50 dark:bg-red-950/30"
                }`}>
                  <p className={`font-semibold mb-1 ${
                    yarnCheck.sufficient ? "text-green-700 dark:text-green-400" : "text-red-700 dark:text-red-400"
                  }`}>
                    {yarnCheck.sufficient ? "✓ Masz wystarczająco włóczki" : "✗ Za mało włóczki"}
                  </p>
                  <div className="grid grid-cols-2 gap-x-4 gap-y-0.5 text-muted-foreground">
                    {yarnCheck.meter_based ? (
                      <>
                        <span>Wymagane (wzór):</span><span className="font-medium text-foreground">{yarnCheck.required_g_orig} g → {yarnCheck.required_m} m</span>
                        <span>Potrzeba Twojej włóczki:</span><span className="font-medium text-foreground">{yarnCheck.required_g_user} g ({yarnCheck.required_m} m)</span>
                        <span>Masz w stashu:</span><span className="font-medium text-foreground">{yarnCheck.available_m} m ({yarnCheck.available_g} g)</span>
                        <span>Motki:</span><span className="font-medium text-foreground">{yarnCheck.total_skeins} × {yarnCheck.length_m_per_skein} m</span>
                        {!yarnCheck.sufficient && (
                          <><span className="text-red-600 dark:text-red-400">Brakuje:</span>
                          <span className="font-medium text-red-600 dark:text-red-400">{yarnCheck.deficit_m} m ({yarnCheck.deficit_g} g)</span></>
                        )}
                      </>
                    ) : (
                      <>
                        <span>Wymagane:</span><span className="font-medium text-foreground">{yarnCheck.required_g} g</span>
                        <span>Dostępne w stashu:</span><span className="font-medium text-foreground">{yarnCheck.available_g} g</span>
                        <span>Motki:</span><span className="font-medium text-foreground">{yarnCheck.total_skeins} × {yarnCheck.weight_g_per_skein} g = {yarnCheck.available_g} g</span>
                        {!yarnCheck.sufficient && (
                          <><span className="text-red-600 dark:text-red-400">Brakuje:</span>
                          <span className="font-medium text-red-600 dark:text-red-400">{yarnCheck.deficit_g} g</span></>
                        )}
                      </>
                    )}
                  </div>
                </div>
              )}
              {yarnCheck?.error && (
                <p className="text-xs text-muted-foreground">{yarnCheck.error}</p>
              )}
              {detailProject.generated_instruction && (
                <div>
                  <p className="font-semibold mb-1">Instrukcja AI:</p>
                  <div
                    className="max-h-64 overflow-y-auto rounded border p-2 instruction-html"
                    dangerouslySetInnerHTML={{ __html: detailProject.generated_instruction }}
                  />
                </div>
              )}
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={handleRegenerate} disabled={regenerating}>
                {regenerating ? "Regeneruję..." : "Regeneruj instrukcję"}
              </Button>
            </DialogFooter>
          </DialogContent>
        )}
      </Dialog>

      {/* ----------------------------------------------------------------- */}
      {/* EDIT STATUS                                                         */}
      {/* ----------------------------------------------------------------- */}
      <Dialog open={!!editStatusId} onOpenChange={(o) => !o && setEditStatusId(null)}>
        <DialogContent>
          <DialogHeader><DialogTitle>Zmień status</DialogTitle></DialogHeader>
          <Select value={newStatus} onValueChange={setNewStatus}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {["Planowany", "W trakcie", "Ukończony"].map((s) => (
                <SelectItem key={s} value={s}>{s}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <DialogFooter>
            <Button onClick={async () => {
              if (!editStatusId) return;
              await api.projects.update(editStatusId, { status: newStatus });
              setEditStatusId(null);
              load();
              toast.success("Status zaktualizowany");
            }}>
              Zapisz
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
