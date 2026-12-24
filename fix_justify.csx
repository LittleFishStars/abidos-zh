EnsureDataLoaded();
GlobalDecompileContext gctx = new(Data);
string Decomp(UndertaleCode c) => new Underanalyzer.Decompiler.DecompileContext(gctx, c, Data.ToolInfo.DecompilerSettings).DecompileToString();

void Patch(string name) {
    var code = Data.Code.ByName(name);
    string src = Decomp(code);
    Console.WriteLine("=== " + name + " len=" + src.Length);
    string old1 = "if ((line_width + arg3 + tag.width) > arg4)\n            {\n                end_index = i - 1;\n                overflow = true;\n                break;\n            }";
    string new1 = "if ((line_width + arg3 + tag.width) > arg4)\n            {\n                end_index = i - 1;\n                overflow = true;\n                if (end_index < arg1)\n                {\n                    end_index = i;\n                }\n                break;\n            }";
    if (src.Contains("end_index < arg1")) { Console.WriteLine("already patched " + name); return; }
    if (!src.Contains(old1)) { Console.WriteLine("PATTERN NOT FOUND in " + name); return; }
    src = src.Replace(old1, new1);
    var g = new UndertaleModLib.Compiler.CodeImportGroup(Data) { AutoCreateAssets = false };
    g.QueueReplace(name, src);
    g.Import();
    Console.WriteLine("patched " + name);
}
Patch("gml_GlobalScript_justify_draw_text_coloredv2");
Patch("gml_GlobalScript_justify_draw_text_coloredv3");
