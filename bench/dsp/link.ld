/* Imagem plana para o emulador: tudo a partir de 0x10000000. */
ENTRY(bench_init)
SECTIONS {
  . = 0x10000000;
  .text : { *(.text .text.*) }
  .rodata : { *(.rodata .rodata.* .srodata .srodata.*) }
  .data : { *(.data .data.* .sdata .sdata.*) }
  .bss (NOLOAD) : { *(.bss .bss.* .sbss .sbss.* COMMON) }
  /DISCARD/ : { *(.ARM.exidx* .ARM.extab* .comment .riscv.attributes .ARM.attributes .init_array* .eh_frame*) }
}
