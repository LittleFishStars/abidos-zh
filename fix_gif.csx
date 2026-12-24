// 修补 ABI-DOS 的两处资源泄漏（用 UndertaleModCli load 执行）：
// 1) gml_Object_o_simulate_Other_15：gif_save 后补 gif_close(gif)。
//    胜利界面触发 GIF 录制时，o_simulate_Alarm_6 会 gif_open 并按帧堆积
//    application_surface（3120x2080x4≈26MB × 约167帧≈4.3GB），原先从不 gif_close，
//    每次通关泄漏数 GB，长时间游玩最终 OOM。
// 2) gml_Object_o_shader_Other_5：第二个 surface_free(surf) 改为 surface_free(surf1)。
EnsureDataLoaded();
GlobalDecompileContext gctx = new(Data);
string Decomp(UndertaleCode c) => new Underanalyzer.Decompiler.DecompileContext(gctx, c, Data.ToolInfo.DecompilerSettings).DecompileToString();

var entry = Data.Code.ByName("gml_Object_o_simulate_Other_15");
string src = Decomp(entry);
if (!src.Contains("gif_close(")) {
    string target = "gif_save(gif, name_gif);";
    if (!src.Contains(target)) throw new Exception("gif_save target not found");
    src = src.Replace(target, target + "\n    gif_close(gif);");
    var group = new UndertaleModLib.Compiler.CodeImportGroup(Data) { AutoCreateAssets = false };
    group.QueueReplace("gml_Object_o_simulate_Other_15", src);
    group.Import();
    Console.WriteLine("patched gml_Object_o_simulate_Other_15");
} else Console.WriteLine("Other_15 already patched");

var entry2 = Data.Code.ByName("gml_Object_o_shader_Other_5");
string src2 = Decomp(entry2);
if (src2.Contains("surface_free(surf);") && src2.Contains("surface_free(surf1)") == false) {
    int idx = src2.LastIndexOf("surface_free(surf);");
    src2 = src2.Remove(idx, "surface_free(surf);".Length).Insert(idx, "surface_free(surf1);");
    var g2 = new UndertaleModLib.Compiler.CodeImportGroup(Data) { AutoCreateAssets = false };
    g2.QueueReplace("gml_Object_o_shader_Other_5", src2);
    g2.Import();
    Console.WriteLine("patched gml_Object_o_shader_Other_5");
} else Console.WriteLine("shader already patched");
