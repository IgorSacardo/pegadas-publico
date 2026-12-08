import Image from "next/image";

import type { Marcador as TipoMarcador } from "@/lib/api";
import { IMAGEM_MARCADOR, ROTULO_MARCADOR } from "@/lib/formatar";

/**
 * Imagem do marcador (M1, M2 ou M3) recortada em círculo. As imagens têm fundo branco;
 * o recorte faz esse fundo virar o próprio disco do marcador, sem alterar o arquivo.
 */
export function Marcador({ marcador, className = "" }: { marcador: TipoMarcador; className?: string }) {
  return (
    <span
      className={`relative block aspect-square overflow-hidden rounded-pilula border-solid borda-controle border-texto bg-superficie ${className}`}
    >
      <Image
        src={IMAGEM_MARCADOR[marcador]}
        alt={`Marcador: ${ROTULO_MARCADOR[marcador]}`}
        fill
        sizes="128px"
      />
    </span>
  );
}
