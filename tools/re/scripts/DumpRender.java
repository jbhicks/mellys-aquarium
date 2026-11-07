// Dump what a binary actually uses and how it renders.
// Run with Ghidra's analyzeHeadless -postScript.
import java.io.FileWriter;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.List;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;

public class DumpRender extends GhidraScript {
    private PrintWriter out;

    @Override
    public void run() throws Exception {
        out = new PrintWriter(new FileWriter("ghidra_out.txt"));
        try {
            dumpExternals();
            dumpStrings();
            dumpFunctionIndex();
            decompileInteresting();
        } catch (Throwable t) {
            out.println("ERROR: " + t);
        } finally {
            out.close();
            println("wrote ghidra_out.txt");
        }
    }

    // every external symbol is an API call the binary makes
    private void dumpExternals() {
        out.println("=== EXTERNAL SYMBOLS (API the binary calls) ===");
        SymbolIterator it = currentProgram.getSymbolTable().getAllSymbols(true);
        List<String> names = new ArrayList<String>();
        while (it.hasNext()) {
            Symbol s = it.next();
            if (s.isExternal()) {
                names.add(s.getName());
            }
        }
        java.util.Collections.sort(names);
        for (String n : names) {
            out.println("EXT " + n);
        }
        out.println("total external symbols: " + names.size());
    }

    // embedded text: shader source, fish names, config keys, file names
    private void dumpStrings() {
        out.println();
        out.println("=== STRINGS (interesting ones) ===");
        int n = 0;
        for (var d : currentProgram.getListing().getDefinedData(true)) {
            Object v = d.getValue();
            if (v == null) continue;
            String s = String.valueOf(v);
            if (s.length() < 5) continue;
            String low = s.toLowerCase();
            if (low.contains("shader") || low.contains("caustic") || low.contains("fish")
                    || low.contains("light") || low.contains(".fx") || low.contains("water")
                    || low.contains("bubble") || low.contains("coral") || low.contains("tang")
                    || low.contains("butterfly") || low.contains("glsl") || low.contains("pixel")
                    || low.contains("render") || low.contains("tank") || low.contains("swim")) {
                out.println("STR @" + d.getAddress() + " : " + s);
                n++;
                if (n > 400) break;
            }
        }
        out.println("interesting strings: " + n);
    }

    // the function inventory, so the render path can be picked out by name
    private void dumpFunctionIndex() {
        out.println();
        out.println("=== FUNCTIONS ===");
        FunctionIterator fi = currentProgram.getFunctionManager().getFunctions(true);
        int n = 0;
        while (fi.hasNext()) {
            Function f = fi.next();
            out.println("FUN " + f.getName(true) + "  size=" + f.getBody().getNumAddresses()
                    + "  sig=" + f.getSignature().getPrototypeString());
            n++;
            if (n > 1200) break;
        }
        out.println("functions: " + n);
    }

    // decompile the functions whose names look like the render path
    private void decompileInteresting() {
        out.println();
        out.println("=== DECOMPILED (render-ish functions) ===");
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        String[] want = {"render", "draw", "frame", "update", "animate", "swim", "light",
                "scene", "tank", "mesh", "vertex", "shader", "caustic", "water", "camera"};
        FunctionIterator fi = currentProgram.getFunctionManager().getFunctions(true);
        int done = 0;
        while (fi.hasNext() && done < 14) {
            Function f = fi.next();
            String nm = f.getName(true).toLowerCase();
            boolean hit = false;
            for (String w : want) {
                if (nm.contains(w)) { hit = true; break; }
            }
            if (!hit) continue;
            try {
                DecompileResults r = di.decompileFunction(f, 60, monitor);
                if (r != null && r.decompileCompleted()) {
                    out.println();
                    out.println("---- " + f.getName(true) + " ----");
                    out.println(r.getDecompiledFunction().getC());
                    done++;
                }
            } catch (Throwable t) {
                // keep going
            }
        }
        di.dispose();
    }
}
