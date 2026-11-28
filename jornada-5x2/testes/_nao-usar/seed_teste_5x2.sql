/* ============================================================================
   SEED MÍNIMO — teste da conferência 5x2 (dezembro/2026)
   ----------------------------------------------------------------------------
   Princípios:
     • NÃO cria funcionário, pessoa nem filial. Reusa as chapas que já existem.
     • NÃO toca no período 1 (que é o "real" da base de exemplo).
     • Escreve SÓ em PFFINANC, no NROPERIODO = 9 (reservado como marcador).
     • Reusa AMOVFUNDIA e PFHSTSAL que já estão em dezembro/2026.
     • Limpeza = uma linha: DELETE ... WHERE NROPERIODO = 9.

   Por que só PFFINANC:
     O SQL do programa separa as horas por período de duas formas —
     pelo PONTO (AMOVFUNDIA, que tem DATA) quando existe, e pelo HORA da
     PFFINANC quando o usuário cadastrou códigos diferentes para A e B.
     Como o ponto de dezembro/2026 já existe para as chapas abaixo, as horas
     vêm de lá. Duplicar AMOVFUNDIA somaria as horas em dobro no teste.

   Rodar:  sqlcmd -S localhost -d RM_EXEMPLO -E -i seed_teste_5x2.sql
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL  smallint = 1,
        @ANO  smallint = 2026,
        @MES  smallint = 12,
        @PER  smallint = 9;   -- período marcador do teste

/* --- proteção: se já existe, não duplica -------------------------------- */
IF EXISTS (SELECT 1 FROM PFFINANC WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO
                                     AND MESCOMP=@MES AND NROPERIODO=@PER)
BEGIN
    PRINT 'JA EXISTE seed no periodo 9. Rode limpar_teste_5x2.sql antes.';
    RETURN;
END

BEGIN TRANSACTION;

/* ---------------------------------------------------------------------------
   Valores copiados do período 1 (mesma competência), para que o teste use
   exatamente os mesmos números que já foram validados à mão.

   HORA está em MINUTOS no RM — 1200 = 20 h.
--------------------------------------------------------------------------- */
INSERT INTO PFFINANC (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO,
                      CODEVENTO, HORA, VALOR)
VALUES
  -- HE 50% · 20 h · metade antes, metade depois do dia 16
  (@COL, '00002', @ANO, @MES, @PER, '0082', 1200,  189.21),

  -- HE 100% · 12 h (8 em A + 4 em B)
  (@COL, '00005', @ANO, @MES, @PER, '0083',  720,  198.25),

  -- Adicional noturno · 80 h (40 + 40)
  (@COL, '00006', @ANO, @MES, @PER, '0155', 4800,   58.21),

  -- Atraso · 1h30 (só em A)
  (@COL, '00007', @ANO, @MES, @PER, '0163',   90,    3.39),

  /* ---------- DSR sobre variáveis (o cenário que faltava) ---------- */

  /* 00002: DSR CORRETO.
     Base variável = 92,41 (A) + 96,81 (B) = 189,22
     Método mês inteiro: 189,22 ÷ (13 úteis + 11 úteis) × (2 + 5 repousos)
                       = 189,22 ÷ 24 × 7 = 55,19
     Esperado: o programa marcar OK. */
  (@COL, '00002', @ANO, @MES, @PER, '0102',    0,   55.19),

  /* 00006: DSR ERRADO de propósito (30,00 em vez de ~17,38).
     Serve para ver o programa apontar divergência no DSR e tentar o
     diagnóstico — que é justamente onde ele hoje depende de digitação. */
  (@COL, '00006', @ANO, @MES, @PER, '0102',    0,   30.00);

DECLARE @n int = @@ROWCOUNT;
COMMIT TRANSACTION;

PRINT 'SEED aplicado: ' + CAST(@n AS varchar) + ' linhas em PFFINANC, periodo 9.';
PRINT 'Para remover: DELETE FROM PFFINANC WHERE CODCOLIGADA=1 AND ANOCOMP=2026 AND MESCOMP=12 AND NROPERIODO=9;';

/* --- conferência rápida ------------------------------------------------- */
SELECT CHAPA, CODEVENTO, HORA AS minutos, VALOR
  FROM PFFINANC
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER
 ORDER BY CHAPA, CODEVENTO;
