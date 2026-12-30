// Liquid glass, as on the Gymodoros website: the photo behind a card bends at the card's edges,
// and red, green and blue bend by different amounts, which gives the rainbow (chroma).
// A website does this with an SVG filter. Phones can't, so a small program for the graphics
// chip (a shader) does the same sums.
import {
  Canvas, Fill, FilterMode, Group, Image, ImageShader, MipmapMode, Rect, Shader, Skia, TileMode, loadData,
  type SkImage,
} from '@shopify/react-native-skia';
import {
  createContext, useCallback, useContext, useEffect, useId, useMemo, useRef, useState,
  type ComponentRef, type ReactNode, type RefObject,
} from 'react';
import { StyleSheet, useWindowDimensions, View, type StyleProp, type ViewStyle } from 'react-native';
import { useDerivedValue, useSharedValue, type SharedValue } from 'react-native-reanimated';
import { controls, glassSurface, PHOTOS, useLook, type GlassKind } from './look';
import { ownPhotoUri } from './ownPhoto';
import type { Mode } from './settings';

const BEND = Skia.RuntimeEffect.Make(`
uniform shader photo;
uniform float4 box;      // where the card is: x, y, width, height
uniform float round_;    // corner radius
uniform float scale;     // how strongly the edges bend
uniform float chroma;    // how far the three colours drift apart
uniform float soften;    // how wide the bent edge is

float toEdge(float2 p, float inset) {
  float2 middle = box.zw / 2.0;
  float r = max(round_ - inset, 2.0);
  float2 q = abs(p - middle) - (middle - inset) + r;
  return length(max(q, float2(0.0))) + min(max(q.x, q.y), 0.0) - r;
}

half4 main(float2 at) {
  float2 p = at - box.xy;
  float inside = clamp(0.5 - toEdge(p, 0.0), 0.0, 1.0);
  if (inside <= 0.0) return half4(0.0);
  float inset = 0.07 * min(box.z, box.w);
  float calm = 0.93 * (1.0 - smoothstep(-2.0 * soften, 2.0 * soften, toEdge(p, inset)));
  float2 bend = mix(p / box.zw, float2(0.5), calm) - 0.5;
  half3 light = half3(
    photo.eval(at + bend * scale).r,
    photo.eval(at + bend * (scale + chroma)).g,
    photo.eval(at + bend * (scale + 2.0 * chroma)).b);
  return half4(light * half(inside), half(inside));
}`)!;

export type ViewRef = ComponentRef<typeof View>;
type Box = { x: number; y: number; width: number; height: number };
type Piece = { box: SharedValue<Box>; kind: GlassKind; radius: number; moves: boolean };

type SceneTools = {
  add(id: string, piece: Piece): () => void;
  root: RefObject<ViewRef | null>;     // for pieces that stay in place
  content: RefObject<ViewRef | null>;  // for pieces that scroll
};
const SceneContext = createContext<SceneTools | null>(null);

/** Covers the screen like CSS "cover", held at the bottom. */
function cover(image: SkImage, width: number, height: number) {
  const zoom = Math.max(width / image.width(), height / image.height());
  const w = image.width() * zoom, h = image.height() * zoom;
  return { x: (width - w) / 2, y: height - h, width: w, height: h };
}

function saturation(s: number) {
  const r = 0.213 * (1 - s), g = 0.715 * (1 - s), b = 0.072 * (1 - s);
  return [r + s, g, b, 0, 0, r, g + s, b, 0, 0, r, g, b + s, 0, 0, 0, 0, 0, 1, 0];
}

// Each photo is loaded once and shared by all screens.
const photos = new Map<string, SkImage>();

/** One colour is a very small picture, so the glass works on it too. */
function plain(color: string) {
  const surface = Skia.Surface.Make(2, 2)!;
  surface.getCanvas().clear(Skia.Color(color));
  surface.flush();
  return surface.makeImageSnapshot();
}

/** The photo of this scene, or nothing while it loads. */
function usePhoto(scene: string): SkImage | undefined {
  const [, redraw] = useState('');
  if (scene.startsWith('solid:') && !photos.has(scene)) photos.set(scene, plain(scene.slice('solid:'.length)));
  useEffect(() => {
    if (photos.has(scene)) return;
    let here = true;
    loadData(scene.startsWith('own:') ? ownPhotoUri(scene) : PHOTOS[scene], data => Skia.Image.MakeImageFromEncoded(data))
      .then(image => {
        if (image) photos.set(scene, image);
        if (here) redraw(scene);
      })
      .catch(() => {});  // without the photo, the plain colour stays
    return () => { here = false; };
  }, [scene]);
  return photos.get(scene);
}

// Blurring costs the most, so each photo is blurred once and then kept.
const blurred = new Map<string, SkImage>();

function blurOnce(key: string, photo: SkImage, wash: string, width: number, height: number, kind: GlassKind) {
  const name = [key, wash, width, height, kind].join();
  let image = blurred.get(name);
  if (!image) {
    const { blur, saturate } = controls.liquidGlass[kind];
    const surface = Skia.Surface.MakeOffscreen(Math.ceil(width), Math.ceil(height));
    if (!surface) return null;
    const canvas = surface.getCanvas();
    const paint = Skia.Paint();
    paint.setColorFilter(Skia.ColorFilter.MakeMatrix(saturation(saturate)));
    if (blur > 0) paint.setImageFilter(Skia.ImageFilter.MakeBlur(blur, blur, TileMode.Clamp, null));
    canvas.drawImageRectOptions(photo, Skia.XYWHRect(0, 0, photo.width(), photo.height()),
      rect(cover(photo, width, height)), FilterMode.Linear, MipmapMode.None, paint);
    const tint = Skia.Paint();
    tint.setColor(Skia.Color(wash));
    canvas.drawRect(Skia.XYWHRect(0, 0, width, height), tint);
    surface.flush();
    image = surface.makeImageSnapshot().makeNonTextureImage()!;
    if (blurred.size > 11) blurred.clear();
    blurred.set(name, image);
  }
  return image;
}

// White words need a dark picture and dark words a bright one, so the veil fits the picture.
const veils = new Map<string, string>();

function veil(scene: string, photo: SkImage, mode: Mode) {
  if (scene.startsWith('solid:')) return 'transparent';
  const name = `${mode} ${scene}`;
  let color = veils.get(name);
  if (!color) {
    const small = Skia.Surface.Make(16, 16)!;
    small.getCanvas().drawImageRectOptions(photo, Skia.XYWHRect(0, 0, photo.width(), photo.height()),
      Skia.XYWHRect(0, 0, 16, 16), FilterMode.Linear, MipmapMode.Linear, Skia.Paint());
    small.flush();
    const dots = small.makeImageSnapshot().readPixels();
    const light: number[] = [];
    for (let i = 0; dots && i < dots.length; i += 4) light.push((0.3 * dots[i] + 0.59 * dots[i + 1] + 0.11 * dots[i + 2]) / 255);
    light.sort((a, b) => a - b);
    // The worst places count: a fifth of the picture is brighter, or darker, than this.
    const worst = light[Math.floor(light.length * (mode === 'dark' ? 0.8 : 0.2))] ?? 0.5;
    const strong = mode === 'dark' ? 0.12 + Math.max(0, worst - 0.3) * 0.75 : 0.45 + Math.max(0, 0.45 - worst) * 0.5;
    color = mode === 'dark' ? `rgba(0,0,0,${strong.toFixed(2)})` : `rgba(255,255,255,${strong.toFixed(2)})`;
    veils.set(name, color);
  }
  return color;
}

const rect = (b: Box) => Skia.XYWHRect(b.x, b.y, b.width, b.height);

function BentPhoto({ piece, scroll, photo }: { piece: Piece; scroll?: SharedValue<number>; photo: SkImage }) {
  const { box, kind, radius, moves } = piece;
  const { scale, chroma, mapBlur } = controls.liquidGlass[kind];
  const y = useDerivedValue(() => box.value.y - (moves && scroll ? scroll.value : 0));
  const x = useDerivedValue(() => box.value.x);
  const width = useDerivedValue(() => box.value.width);
  const height = useDerivedValue(() => box.value.height);
  const uniforms = useDerivedValue(() => ({
    box: [box.value.x, y.value, Math.max(box.value.width, 1), Math.max(box.value.height, 1)],
    round_: Math.min(radius, box.value.height / 2),
    scale, chroma, soften: mapBlur,
  }));
  return (
    <Rect x={x} y={y} width={width} height={height}>
      <Shader source={BEND} uniforms={uniforms}>
        <ImageShader image={photo} tx="clamp" ty="clamp" />
      </Shader>
    </Rect>
  );
}

type SceneProps = {
  children: ReactNode;
  scroll?: SharedValue<number>;
  content?: RefObject<ViewRef | null>;
  always?: Mode;
};

/** A whole screen: the photo, and on top of it everything made of glass. */
export function Scene({ children, scroll, content, always }: SceneProps) {
  const { width, height } = useWindowDimensions();
  const { mode, scene } = useLook(always);
  const photo = usePhoto(scene);
  const wash = photo ? veil(scene, photo, mode) : '';
  const [pieces, setPieces] = useState<Record<string, Piece>>({});
  const root = useRef<ViewRef>(null);
  const none = useRef<ViewRef>(null);
  const [size, setSize] = useState({ width, height });

  const add = useCallback((id: string, piece: Piece) => {
    setPieces(all => ({ ...all, [id]: piece }));
    return () => setPieces(({ [id]: gone, ...rest }) => rest);
  }, []);
  const tools = useMemo(() => ({ add, root, content: content ?? none }), [add, content]);

  return (
    <SceneContext.Provider value={tools}>
      <View ref={root} collapsable={false} style={{ flex: 1, backgroundColor: '#1a2226' }}
        onLayout={e => setSize(e.nativeEvent.layout)}>
        <Canvas style={StyleSheet.absoluteFill}>
          {photo && <>
            <Image image={photo} rect={rect(cover(photo, size.width, size.height))} fit="fill" />
            <Fill color={wash} />
            <Group>
              {Object.entries(pieces).map(([id, piece]) => {
                const soft = blurOnce(scene, photo, wash, size.width, size.height, piece.kind);
                return soft && <BentPhoto key={id} piece={piece} scroll={scroll} photo={soft} />;
              })}
            </Group>
          </>}
        </Canvas>
        {children}
      </View>
    </SceneContext.Provider>
  );
}

type GlassProps = {
  children?: ReactNode;
  kind?: GlassKind;
  radius?: number;
  fixed?: boolean;  // stays in place while the page scrolls
  always?: Mode;
  style?: StyleProp<ViewStyle>;
};

export function Glass({ children, kind = 'panel', radius = controls.shape.cardRadius, fixed, always, style }: GlassProps) {
  const scene = useContext(SceneContext)!;
  const { colors } = useLook(always);
  const me = useRef<ViewRef>(null);
  const id = useId();
  const box = useSharedValue<Box>({ x: 0, y: 0, width: 0, height: 0 });

  useEffect(() => scene.add(id, { box, kind, radius, moves: !fixed }), [scene, id, kind, radius, fixed]);

  const measure = () => {
    const parent = (fixed ? scene.root : scene.content).current;
    if (parent) me.current?.measureLayout(parent, (x, y, width, height) => {
      box.value = { x, y, width, height };
    });
  };

  return (
    <View ref={me} collapsable={false} onLayout={measure} style={[glassSurface(colors, radius), style]}>
      {children}
    </View>
  );
}

/** Glass that covers what scrolls beneath it: the bar at the bottom. It has a small canvas of its own. */
export function SolidGlass({ children, radius, at, style }: {
  children: ReactNode; radius: number; at: Box; style?: StyleProp<ViewStyle>;
}) {
  const { width, height } = useWindowDimensions();
  const { mode, colors, scene } = useLook();
  const photo = usePhoto(scene);
  const box = useSharedValue(at);
  useEffect(() => { box.value = at; }, [at.x, at.y, at.width, at.height]);
  const soft = photo && blurOnce(scene, photo, veil(scene, photo, mode), width, height, 'bottomBar');

  return (
    <View style={[{ position: 'absolute', left: at.x, top: at.y, width: at.width, height: at.height }, style]}>
      <Canvas style={StyleSheet.absoluteFill}>
        {soft && <Group transform={[{ translateX: -at.x }, { translateY: -at.y }]}>
          <BentPhoto piece={{ box, kind: 'bottomBar', radius, moves: false }} photo={soft} />
        </Group>}
      </Canvas>
      <View style={[StyleSheet.absoluteFill, glassSurface(colors, radius), { backgroundColor: colors.bar }]} />
      {children}
    </View>
  );
}
