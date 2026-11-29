/* ============================================================================
   CLONAR O EVENTO TRADICIONAL PARA O DE 210h — campo a campo
   ----------------------------------------------------------------------------
   POR QUE ESTE SCRIPT EXISTE
     Os eventos 2xxx foram criados listando colunas a dedo. A comparação
     campo a campo (comparar_evento_campo_a_campo.sql) mostrou ~12 incidências
     divergentes: INCIRRF=0, INCPIS=0, INCRAIS=0, INCPENSAO=0, INCINFREND=0,
     INCTERCOFERIAS=0, INCVALETRANSP=0, INCSALFAMILIA=0, INCSUBSTITUICAO=0,
     TEMINTCONTCC/D=0. Ou seja: o evento calculava certo mas NÃO ENTRAVA em
     nenhuma base de cálculo. HE que não incide IRRF é erro de folha.

   O QUE FAZ
     Copia do tradicional para o 210h TODAS as colunas de PEVENTO, menos as
     cinco que é intencional que difiram:
         CODIGO · DESCRICAO · FORMULAVALOR · PRIORIDADE · ID
     Assim, tudo que o tradicional tem (incidências, totalizador, contas,
     rateio, flags) é herdado — e qualquer campo novo que a TOTVS inclua em
     versões futuras também passa, sem precisar editar este script.

   É UPDATE, não DELETE+INSERT: as linhas de PFFINANC que apontam para os
   eventos 2xxx continuam válidas.

   COMO RODAR
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i clonar_evento_210h.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i clonar_evento_210h.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COMMIT bit = $(COMMIT), @sql nvarchar(max), @rows int = -1;

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* colunas a copiar: todas, menos CODCOLIGADA/CODIGO (chave), ID e as
   quatro que mudam de propósito */
DECLARE @sets nvarchar(max);
SELECT @sets = STRING_AGG(CAST('N.' + QUOTENAME(name) + ' = T.' + QUOTENAME(name) AS nvarchar(max)), ',')
  FROM sys.columns
 WHERE object_id = OBJECT_ID('dbo.PEVENTO')
   AND name NOT IN ('CODCOLIGADA','CODIGO','ID','DESCRICAO','FORMULAVALOR','PRIORIDADE');

SELECT @sql = N'
;WITH pares(novo,trad) AS (
   SELECT v.a, v.b FROM (VALUES (''2082'',''0082''),(''2083'',''0083''),(''2155'',''0155'')) v(a,b)
)
UPDATE N SET ' + @sets + N'
  FROM dbo.PEVENTO N
  JOIN pares P ON N.CODCOLIGADA = 1 AND N.CODIGO = P.novo
  JOIN dbo.PEVENTO T ON T.CODCOLIGADA = 1 AND T.CODIGO = P.trad;
SET @r = @@ROWCOUNT;';

PRINT '--- divergencias ANTES ---';
SELECT RTRIM(CODIGO) AS COD,
       CAST(INCIRRF AS int) AS IRRF, CAST(INCPIS AS int) AS PIS, CAST(INCRAIS AS int) AS RAIS,
       CAST(INCINFREND AS int) AS FER, CAST(INCTERCOFERIAS AS int) AS TERCO,
       CAST(INCVALETRANSP AS int) AS VT, CAST(INCSALFAMILIA AS int) AS SALFAM,
       CAST(INCPENSAO AS int) AS PENSAO, CAST(INCSUBSTITUICAO AS int) AS SUBST,
       CAST(TEMINTCONTCC AS int) AS TCC, CAST(TEMINTCONTCD AS int) AS TCD
  FROM PEVENTO WHERE CODCOLIGADA=1 AND CODIGO LIKE '2___' ORDER BY CODIGO;

BEGIN TRANSACTION;
EXEC sp_executesql @sql, N'@r int OUTPUT', @r = @rows OUTPUT;
PRINT '';
PRINT '--- linhas atualizadas: ' + CAST(@rows AS varchar) + ' ---';

PRINT '--- divergencias DEPOIS (tem que espelhar o tradicional) ---';
SELECT RTRIM(CODIGO) AS COD,
       CAST(INCIRRF AS int) AS IRRF, CAST(INCPIS AS int) AS PIS, CAST(INCRAIS AS int) AS RAIS,
       CAST(INCINFREND AS int) AS FER, CAST(INCTERCOFERIAS AS int) AS TERCO,
       CAST(INCVALETRANSP AS int) AS VT, CAST(INCSALFAMILIA AS int) AS SALFAM,
       CAST(INCPENSAO AS int) AS PENSAO, CAST(INCSUBSTITUICAO AS int) AS SUBST,
       CAST(TEMINTCONTCC AS int) AS TCC, CAST(TEMINTCONTCD AS int) AS TCD
  FROM PEVENTO WHERE CODCOLIGADA=1 AND CODIGO IN ('2082','0082','2083','0083','2155','0155')
 ORDER BY CODIGO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — eventos 210h agora sao clones fieis dos tradicionais.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado. Rode comparar_evento_campo_a_campo.sql para ver o estado.';
END
