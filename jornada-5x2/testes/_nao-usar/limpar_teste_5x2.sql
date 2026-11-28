/* ============================================================================
   LIMPEZA — remove tudo que o seed_teste_5x2.sql criou
   ----------------------------------------------------------------------------
   O seed escreve SÓ em PFFINANC (período 9). Este script remove exatamente
   isso e nada mais. Antes de apagar, mostra o que vai sair.

   Rodar:  sqlcmd -S localhost -d RM_EXEMPLO -E -i limpar_teste_5x2.sql
============================================================================ */

SET NOCOUNT ON;

DECLARE @COL smallint = 1, @ANO smallint = 2026, @MES smallint = 12, @PER smallint = 9;

PRINT '--- O QUE VAI SER REMOVIDO ---';
SELECT CHAPA, CODEVENTO, HORA AS minutos, VALOR
  FROM PFFINANC
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER
 ORDER BY CHAPA, CODEVENTO;

DELETE FROM PFFINANC
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;

PRINT '--- REMOVIDAS: ' + CAST(@@ROWCOUNT AS varchar) + ' linha(s) ---';

/* Prova de que nada sobrou e que o período 1 (real) está intacto */
SELECT NROPERIODO, COUNT(*) AS linhas
  FROM PFFINANC
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES
 GROUP BY NROPERIODO
 ORDER BY NROPERIODO;
