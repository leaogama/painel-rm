/* Compara o evento NOVO (2xxx) com o TRADICIONAL de origem (0xxx), campo a campo.
   Levanta toda divergência de configuração — o evento novo tem que ser fiel ao
   tradicional em tudo, menos no que é o objetivo da mudança (fórmula e prioridade).
   Só leitura. */
SET NOCOUNT ON;

DECLARE @colsCast nvarchar(max), @colsUnp nvarchar(max), @sql nvarchar(max);
SELECT @colsCast = STRING_AGG(CAST('CAST(' + QUOTENAME(name) + ' AS nvarchar(400)) AS ' + QUOTENAME(name) AS nvarchar(max)), ','),
       @colsUnp  = STRING_AGG(CAST(QUOTENAME(name) AS nvarchar(max)), ',')
  FROM sys.columns
 WHERE object_id = OBJECT_ID('dbo.PEVENTO')
   AND name NOT IN ('CODIGO','CODCOLIGADA');

SELECT @sql = N'
;WITH pares(novo,trad) AS (
   SELECT v.a, v.b FROM (VALUES (''2082'',''0082''),(''2083'',''0083''),(''2155'',''0155'')) v(a,b)
), u AS (
   SELECT CODIGO COLLATE DATABASE_DEFAULT AS CODIGO, campo,
          CAST(valor AS nvarchar(4000)) COLLATE DATABASE_DEFAULT AS v
     FROM (SELECT CODIGO COLLATE DATABASE_DEFAULT AS CODIGO, ' + @colsCast + N'
             FROM dbo.PEVENTO
            WHERE CODCOLIGADA=1
              AND CODIGO IN (''2082'',''0082'',''2083'',''0083'',''2155'',''0155'')) p
   UNPIVOT (valor FOR campo IN (' + @colsUnp + N')) x
)
SELECT P.novo AS NOVO, P.trad AS TRAD, A.campo AS CAMPO,
       LEFT(ISNULL(T.v,''(nulo)''),40) AS TRADICIONAL,
       LEFT(ISNULL(N.v,''(nulo)''),40) AS NOVO_VALOR
  FROM pares P
  JOIN u A ON A.CODIGO = P.novo
  LEFT JOIN u T ON T.CODIGO = P.trad AND T.campo = A.campo
  LEFT JOIN u N ON N.CODIGO = P.novo AND N.campo = A.campo
 WHERE ISNULL(T.v, ''¤'') <> ISNULL(N.v, ''¤'')
 ORDER BY P.novo, A.campo;';

EXEC sp_executesql @sql;
