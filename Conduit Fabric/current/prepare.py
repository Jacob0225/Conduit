"""Generate mechanical mapping/API adaptations; canonical source trees stay intact."""
import json
import shutil
import sys
import re
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]
matrix = json.loads((root / 'testing/blockus-matrix.json').read_text())
group = next(g for g in matrix['groups'] if g['id'] == sys.argv[1])
output = Path(sys.argv[2])
if output.name != 'compat-sources' or not output.resolve().is_relative_to((here / 'build').resolve()):
    raise ValueError('Generated sources must stay inside this project build directory')
if output.exists():
    shutil.rmtree(output)
source = here.parent / 'sources' / group['source'] / 'src'
for environment in ('main', 'client'):
    shutil.copytree(source / environment, output / environment, dirs_exist_ok=True)
shutil.copytree(here.parent / 'shared', output / 'client/java', dirs_exist_ok=True)

for path in output.rglob('*.java'):
    text = path.read_text()
    # The server-menu location is consistent across all version groups.
    if path.name == 'ConduitClient.java':
        text = text.replace('import net.minecraft.client.gui.screens.TitleScreen;',
                            'import net.minecraft.client.gui.screens.multiplayer.JoinMultiplayerScreen;')
        text = text.replace('instanceof TitleScreen', 'instanceof JoinMultiplayerScreen')
        text = text.replace('new GearButton(screen, width - 26, 6)', 'new GearButton(screen, 6, 6)')
    text = text.replace('"Title-screen gear"', '"Server-menu gear"')
    text = text.replace('"Show the Conduit gear on the main menu."',
                        '"Show the Conduit gear on the multiplayer menu."')
    # Empty transfer state still marks a connection as a server transfer.
    text = text.replace('new net.minecraft.client.multiplayer.TransferState(java.util.Map.of())', 'null')
    text = text.replace('new net.minecraft.client.multiplayer.TransferState(\n                        java.util.Map.of(), java.util.Map.of(), false)', 'null')
    if path.name == 'ModReviewScreen.java' and group['source'] != '26.3':
        # Hotwire may return to its parent during a resource reload. Bring the
        # completed review back so the normal Join action stays reachable.
        setter = 'setScreenAndShow' if group['compile'] == '26.2' else 'setScreen'
        anchor = 'progressShower(ConduitUi.GREEN);\n                applyPhaseButtons();\n            }));'
        text = text.replace(anchor, 'progressShower(ConduitUi.GREEN);\n                applyPhaseButtons();\n                minecraft.' + setter + '(this);\n            }));')
        if group['compile'] == '1.21.1':
            text = text.replace('plan.accept().whenComplete((done, error) ->', '''java.util.Set<net.minecraft.resources.ResourceLocation> previousItemIds =
                    new java.util.HashSet<>(net.minecraft.core.registries.BuiltInRegistries.ITEM.keySet());
            plan.accept().whenComplete((done, error) ->''')
            # The older model loader can bake before newly added registrations
            # settle. Queue a full reload and restore Join only when it finishes.
            text = text.replace('minecraft.setScreen(this);\n            }));', '''// 1.21.1 registers item model locations only during ItemRenderer startup.
                // Add locations for genuinely new items; preserve existing custom models.
                var itemRegistry = net.minecraft.core.registries.BuiltInRegistries.ITEM;
                var itemModels = minecraft.getItemRenderer().getItemModelShaper();
                for (var item : itemRegistry) {
                    var itemId = itemRegistry.getKey(item);
                    if (!previousItemIds.contains(itemId)) {
                        itemModels.register(item, net.minecraft.client.resources.model.ModelResourceLocation.inventory(itemId));
                    }
                }
                LOGGER.info("Reloading live-loaded mod resources before joining");
                minecraft.reloadResourcePacks().whenComplete((ignored, reloadFailure) -> minecraft.execute(() -> {
                    if (reloadFailure != null) {
                        hotwireApplied = false;
                        hotwireFallback(reloadFailure, "Live resource reload failed.");
                    }
                    minecraft.setScreen(this);
                }));
            }));''')
    if group['compile'] in ('1.21.2', '1.21.4', '1.21.5'):
        for texture in ('CONDUIT_TEXTURE', 'GEAR_TEXTURE'):
            text = text.replace('.blit(' + texture + ',',
                                '.blit(net.minecraft.client.renderer.RenderType::guiTextured, ' + texture + ',')
    if group['compile'] in ('1.21.2', '1.21.4', '1.21.5', '1.21.6'):
        # Newer blit overloads take texture coordinates before destination size.
        text = text.replace('-half, -halfH, half * 2, halfH * 2, 0.0F, 0.0F,',
                            '-half, -halfH, 0.0F, 0.0F, half * 2, halfH * 2,')
        text = text.replace('-32, -32, 64, 64, 0.0F, 0.0F,',
                            '-32, -32, 0.0F, 0.0F, 64, 64,')
        text = text.replace('x, y, SIZE, SIZE + 1, 0.0F, 0.0F,',
                            'x, y, 0.0F, 0.0F, SIZE, SIZE + 1,')
    if group['compile'] == '1.21.6':
        for texture in ('CONDUIT_TEXTURE', 'GEAR_TEXTURE'):
            text = text.replace('.blit(' + texture + ',',
                                '.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, ' + texture + ',')
        text = text.replace('.pushPose()', '.pushMatrix()').replace('.popPose()', '.popMatrix()')
        text = re.sub(r'\.translate\(([^\n;]*), 0\.0F\)', r'.translate(\1)', text)
        text = re.sub(r'\.scale\(([^\n;]*), 1\.0F\)', r'.scale(\1)', text)
        text = text.replace('.mulPose(com.mojang.math.Axis.ZP.rotation(angle))', '.rotate(angle)')
        text = text.replace('screen.setTooltipForNextRenderPass(s)', 'g.setTooltipForNextFrame(s, mx, my)')
        text = text.replace('screen.setTooltipForNextRenderPass(lines)', 'g.setTooltipForNextFrame(lines, mx, my)')
        text = text.replace('screen.setTooltipForNextRenderPass(TOOLTIP)', 'graphics.setTooltipForNextFrame(TOOLTIP, mouseX, mouseY)')
    if group['compile'] in ('1.21.9', '1.21.11', '26.1'):
        if not group['compile'].startswith('26.'):
            if group['compile'] == '1.21.9':
                text = text.replace('Identifier', 'ResourceLocation')
            text = text.replace('GuiGraphicsExtractor', 'GuiGraphics')
            text = text.replace('extractWidgetRenderState', 'renderWidget')
            text = text.replace('extractContents', 'renderWidget' if group['compile'] == '1.21.9' else 'renderContents')
            text = text.replace('extractRenderState', 'render').replace('extractBackground', 'renderBackground')
            text = text.replace('extractContent', 'renderContent')
            text = text.replace('afterExtract', 'afterRender')
            text = text.replace('Screens.getWidgets(', 'Screens.getButtons(')
            if group['compile'] == '1.21.9':
                text = text.replace('net.minecraft.util.Util', 'net.minecraft.Util')
            text = text.replace('g.text(', 'g.drawString(')
        text = text.replace('.setScreenAndShow(', '.setScreen(')
    path.write_text(text)

metadata = output / 'main/resources/fabric.mod.json'
mod = json.loads(metadata.read_text())
mod['version'] = matrix['modVersion']
mod['depends']['minecraft'] = group['range']
mod['depends']['java'] = '>=' + str(group['java'])
mod['depends']['fabricloader'] = '>=0.19.5'
metadata.write_text(json.dumps(mod, indent=2) + '\n')
for path in output.rglob('*mixins.json'):
    config = json.loads(path.read_text())
    config['compatibilityLevel'] = 'JAVA_' + str(group['java'])
    path.write_text(json.dumps(config, indent=2) + '\n')
