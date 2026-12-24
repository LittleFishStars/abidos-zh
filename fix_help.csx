EnsureDataLoaded();
GlobalDecompileContext gctx = new(Data);
var settings = Data.ToolInfo.DecompilerSettings;
string Decomp(UndertaleCode c) => new Underanalyzer.Decompiler.DecompileContext(gctx, c, settings).DecompileToString();

var entry = Data.Code.ByName("gml_Object_o_help_Step_0");
string src = Decomp(entry);
Console.WriteLine("help step len=" + src.Length);
if (!src.Contains("help_last_icon")) {
    string oldBlock = @"icon = collision_point(mouse_x, mouse_y, o_deactivator, false, true);
if (icon && icon.prohibir)
{
    activo = 1;
    xxx = icon.x;
    yyy = icon.y;
    jj = 0;
    icon_name = object_get_name(icon.object_index);
    priority = ""无"";
    txt = scr_text(icon_name);
    prepared_text = justify_parse_text_coloredv2(txt, global.finstructions_CJK);
    draw_set_font(global.f_icons_CJK);
    recommended = icon.recommended;
}";
    if (!src.Contains(oldBlock)) { Console.WriteLine("BLOCK NOT FOUND"); throw new Exception("block not found"); }
    string newBlock = @"icon = collision_point(mouse_x, mouse_y, o_deactivator, false, true);
if (icon && icon.prohibir)
{
    if (icon != help_last_icon)
    {
        help_last_icon = icon;
        activo = 1;
        xxx = icon.x;
        yyy = icon.y;
        jj = 0;
        icon_name = object_get_name(icon.object_index);
        priority = ""无"";
        txt = scr_text(icon_name);
        prepared_text = justify_parse_text_coloredv2(txt, global.finstructions_CJK);
        draw_set_font(global.f_icons_CJK);
        recommended = icon.recommended;
    }
}
else
{
    help_last_icon = noone;
}";
    src = src.Replace(oldBlock, newBlock);
    var g = new UndertaleModLib.Compiler.CodeImportGroup(Data) { AutoCreateAssets = false };
    g.QueueReplace("gml_Object_o_help_Step_0", src);
    g.Import();
    Console.WriteLine("patched o_help_Step_0");
}
